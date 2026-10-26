"""Tests for the dispatcher. Run: python3 -m unittest discover -s scripts/tests

Each test builds a throwaway git repo, so nothing here touches a real project.
"""

import datetime
import io
import os
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from pipeline_lib import build_id, cli, layout, state  # noqa: E402

# Base.setUp makes the user "t" on branch main, so the first build of the day is T<YYMMDD>.main.01
TODAY = datetime.date.today().strftime("%y%m%d")
ID = "T%s.main.01" % TODAY
ID2 = "T%s.main.02" % TODAY
BUILD = ID + ".thing"
REQS = "docs/development/%s/1-requirements.md" % BUILD
DESIGN = "docs/development/%s/2-design.md" % BUILD
DEV = "docs/development/%s/3-development.md" % BUILD
REVIEW = "docs/development/%s/4-review.md" % BUILD
PUBLISH = "docs/development/%s/5-publish.md" % BUILD
STATE = "docs/development/%s/0-build.md" % BUILD
VERSIONS = "docs/development/VERSIONS.md"


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(self._cleanup)
        self.prev = os.getcwd()
        os.chdir(self.tmp)
        subprocess.run(["git", "init", "-q", "-b", "main", "."], check=True)
        for key, value in (("user.email", "t@t"), ("user.name", "t")):
            subprocess.run(["git", "config", key, value], check=True)

    def _cleanup(self):
        os.chdir(self.prev)

    def run_cmd(self, *argv):
        """Returns (exit code, stdout+stderr)."""
        out = io.StringIO()
        err = io.StringIO()
        code = cli.main(list(argv), cli.Out(out, err))
        return code, out.getvalue() + err.getvalue()

    def read(self, path):
        with open(path, encoding="utf-8") as fh:
            return fh.read()

    def write(self, path, text):
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(text)

    def patch(self, path, old, new):
        self.write(path, self.read(path).replace(old, new))

    def good_requirements(self):
        self.patch(REQS, "| M1 |  |  | proposed |", "| M1 | Do the thing | `make demo` | 2026-10-08 |")
        self.patch(REQS, "| # | Deferred | Where it goes |\n|---|---|---|",
                   "| # | Deferred | Where it goes |\n|---|---|---|\n| W1 | Other thing | Build 02 |")

    def log(self, path):
        """An edit-log entry, which every phase document needs before sign-off (C19)."""
        self.patch(path, "## Edit log\n", "## Edit log\n\n- **2026-10-08** — written\n")

    def good_brief(self):
        self.patch("docs/project.md", "| test | — |", "| test | python3 |")

    def start(self, *extra):
        self.run_cmd("new", "thing", *extra)
        self.good_brief()

    def through_requirements(self):
        self.start()
        self.run_cmd("phase", "1-requirements")
        self.good_requirements()
        self.log(REQS)
        return self.run_cmd("signoff")

    def plan_version(self, version="none", stage=""):
        """Record the version design plans, as the design phase does (C23)."""
        fm, body = state.read(STATE)
        fm["version"] = version
        if stage:
            fm["stage"] = stage
        state.write(STATE, fm, body)

    def through_design(self):
        self.through_requirements()
        self.run_cmd("phase", "2-design")
        self.plan_version()
        self.patch(DESIGN, "| # | Satisfied by |\n|---|---|",
                   "| # | Satisfied by |\n|---|---|\n| M1 | The thing doer |")
        self.run_cmd("evidence", "echo proof")
        self.log(DESIGN)
        return self.run_cmd("signoff")

    def accept(self, rid="M1", verdict="Pass"):
        """Record an acceptance verdict, as the development cycle does."""
        self.patch(DEV, "| # | Requirement | Demonstrated by | Verdict |\n|---|---|---|---|",
                   "| # | Requirement | Demonstrated by | Verdict |\n|---|---|---|---|\n"
                   "| %s | Do the thing | `make demo` | %s |" % (rid, verdict))

    def through_development(self):
        self.through_design()
        self.run_cmd("phase", "3-development")
        self.accept()
        self.log(DEV)
        self.commit()
        return self.run_cmd("signoff")

    def review(self, acceptance=True, next_steps=True, verdict="Pass", met="Pass", owed="—"):
        self.run_cmd("phase", "4-review")
        header = ("| # | Requirement | At development | Now | Owed to publish |\n"
                  "|---|---|---|---|---|")
        if met is not None:
            self.patch(REVIEW, header, header + "\n| M1 | Do the thing | Pass | %s | %s |"
                       % (met, owed))
        if acceptance:
            self.patch(REVIEW, "| # | Check | How | Result |\n|---|---|---|---|",
                       "| # | Check | How | Result |\n|---|---|---|---|\n"
                       "| F1 | It still starts | `make demo` | %s |" % verdict)
        if next_steps:
            self.patch(REVIEW, "## Next steps\n", "## Next steps\n\n- Build 02: the next thing.\n")
        self.log(REVIEW)

    def through_review(self):
        self.through_development()
        self.review()
        self.commit()
        return self.run_cmd("signoff")

    def publish_phase(self):
        self.run_cmd("phase", "5-publish")
        self.log(PUBLISH)

    def head(self):
        return subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True,
                              text=True, check=True).stdout.strip()

    def commit(self):
        subprocess.run(["git", "add", "-A"], check=True)
        subprocess.run(["git", "commit", "-qm", "wip"], check=True)


class TestNew(Base):
    def test_allocates_numbers_in_order(self):
        self.run_cmd("new", "first")
        self.run_cmd("new", "second")
        root = layout.repo_root()
        self.assertEqual(layout.builds(root), [ID + ".first", ID2 + ".second"])

    def test_same_slug_gets_its_own_id(self):
        self.run_cmd("new", "thing")
        code, _ = self.run_cmd("new", "thing")
        self.assertEqual(code, 0)
        self.assertEqual(layout.builds(layout.repo_root()), [BUILD, ID2 + ".thing"])

    def test_refuses_bad_slug(self):
        code, text = self.run_cmd("new", "Not A Slug")
        self.assertEqual(code, 1)
        self.assertIn("lowercase", text)

    def test_scaffolds_brief_and_index(self):
        self.run_cmd("new", "thing")
        self.assertTrue(os.path.exists("docs/project.md"))
        self.assertTrue(os.path.exists("docs/development/README.md"))

    def test_records_the_current_format(self):
        from pipeline_lib import model
        self.run_cmd("new", "thing")
        fm, _ = state.read(STATE)
        self.assertEqual(fm["format"], str(model.FORMAT))

    def test_is_idempotent(self):
        self.run_cmd("new", "thing")
        before = self.read(STATE)
        self.run_cmd("new", "thing")
        self.assertEqual(before, self.read(STATE))


class TestPhase(Base):
    def test_refuses_unsigned_predecessor(self):
        self.start()
        code, text = self.run_cmd("phase", "2-design")
        self.assertEqual(code, 1)
        self.assertIn("not signed off", text)

    def test_refuses_to_skip_a_phase(self):
        self.through_requirements()
        code, text = self.run_cmd("phase", "3-development")
        self.assertEqual(code, 1)
        self.assertIn("2-design", text)

    def test_force_records_the_shortcut(self):
        self.through_requirements()
        self.run_cmd("phase", "3-development", "--force")
        fm, _ = state.read(STATE)
        self.assertIn("3-development", fm["forced"])

    def test_refuses_while_blocked(self):
        self.start()
        fm, body = state.read(STATE)
        fm["status"] = "blocked"
        state.write(STATE, fm, body)
        code, text = self.run_cmd("phase", "1-requirements")
        self.assertEqual(code, 1)
        self.assertIn("blocked", text)

    def test_release_names_are_refused_as_out_of_scope(self):
        self.start()
        for name in ("7-release", "release"):
            code, text = self.run_cmd("phase", name)
            self.assertEqual(code, 1, name)
            self.assertIn("out of scope", text)

    def test_beta_is_a_version_stage_not_a_state_key(self):
        from pipeline_lib import model
        self.assertNotIn("beta", model.OPTIONAL_KEYS)
        self.assertIn("accepted", model.OPTIONAL_KEYS)

    def test_going_back_needs_reopen(self):
        self.through_development()
        self.run_cmd("phase", "4-review")
        code, text = self.run_cmd("phase", "3-development")
        self.assertEqual(code, 1)
        self.assertIn("--reopen", text)

    def test_reopen_unsigns_that_phase_and_later_and_clears_accepted(self):
        self.through_development()
        self.run_cmd("phase", "4-review")
        code, text = self.run_cmd("phase", "3-development", "--reopen")
        self.assertEqual(code, 0, text)
        fm, _ = state.read(STATE)
        self.assertEqual(fm["phase"], "3-development")
        self.assertEqual(fm["signed_off"], ["1-requirements", "2-design"])
        self.assertNotIn("accepted", fm)
        self.assertIn("3-development", fm["reopened"])

    def test_reaccepting_after_reopen_records_the_new_commit(self):
        self.through_development()
        first = self.head()
        self.run_cmd("phase", "4-review")
        self.run_cmd("phase", "3-development", "--reopen")
        self.write("fix.txt", "a fix")
        self.commit()
        code, text = self.run_cmd("signoff")
        self.assertEqual(code, 0, text)
        fm, _ = state.read(STATE)
        self.assertNotEqual(fm["accepted"], first)
        self.assertEqual(fm["accepted"], self.head())

    def test_retired_phase_name_points_at_its_replacement(self):
        self.through_design()
        for old, new in (("3-implementation", "3-development"), ("4-testing", "3-development"),
                         ("5-review", "4-review")):
            code, text = self.run_cmd("phase", old)
            self.assertEqual(code, 1, old)
            self.assertIn(new, text)

    def test_small_build_gets_no_phase_document(self):
        self.run_cmd("new", "thing", "--small")
        self.run_cmd("phase", "1-requirements")
        self.assertFalse(os.path.exists(REQS))

    def test_exactly_one_nav_region_after_repeated_index(self):
        self.through_requirements()
        for _ in range(3):
            self.run_cmd("index")
        self.assertEqual(self.read(REQS).count("<!-- pipeline:nav -->"), 1)

    def test_legacy_fences_are_renamed_not_duplicated(self):
        self.through_requirements()
        self.patch(REQS, "pipeline:nav", "gravity:nav")
        self.patch("docs/development/README.md", "pipeline:index", "gravity:index")
        self.run_cmd("index")
        text = self.read(REQS)
        self.assertEqual(text.count("<!-- pipeline:nav -->"), 1)
        self.assertNotIn("gravity:", text)
        index = self.read("docs/development/README.md")
        self.assertEqual(index.count("<!-- pipeline:index -->"), 1)
        self.assertNotIn("gravity:", index)


class TestCheck(Base):
    def test_passes_a_well_formed_build(self):
        self.through_requirements()
        code, text = self.run_cmd("check")
        self.assertEqual(code, 0, text)

    def _codes(self):
        return self.run_cmd("check")[1]

    def test_c1_missing_key(self):
        self.start()
        self.patch(STATE, "size: standard\n", "")
        self.assertIn("C1", self._codes())

    def test_c1_bad_vocabulary(self):
        self.start()
        self.patch(STATE, "status: in-progress", "status: nearly-done")
        self.assertIn("C1", self._codes())

    def test_c2_build_folder_mismatch(self):
        self.start()
        self.patch(STATE, "build: " + BUILD, "build: 09-other")
        self.assertIn("C2", self._codes())

    def test_c3_future_date(self):
        self.start()
        self.patch(STATE, "updated: %s" % state.today(), "updated: 2099-01-01")
        self.assertIn("C3", self._codes())

    def test_c4_empty_next(self):
        self.start()
        fm, body = state.read(STATE)
        fm["next"] = ""
        state.write(STATE, fm, body)
        self.assertIn("C4", self._codes())

    def test_c5_signed_off_inconsistent(self):
        self.through_requirements()
        self.run_cmd("phase", "2-design")
        fm, body = state.read(STATE)
        fm["signed_off"] = []
        state.write(STATE, fm, body)
        self.assertIn("C5", self._codes())

    def test_c6_missing_phase_document(self):
        self.through_requirements()
        os.remove(REQS)
        self.assertIn("C6", self._codes())

    def test_c7_requirement_without_text(self):
        self.start()
        self.run_cmd("phase", "1-requirements")
        self.patch(REQS, "| # | Deferred | Where it goes |\n|---|---|---|",
                   "| # | Deferred | Where it goes |\n|---|---|---|\n| W1 | x | Build 02 |")
        self.assertIn("C7", self._codes())

    def test_c7_wrong_section_for_id(self):
        self.start()
        self.run_cmd("phase", "1-requirements")
        self.good_requirements()
        self.patch(REQS, "| M1 | Do the thing |", "| S9 | Do the thing |")
        text = self._codes()
        self.assertIn("C7", text)

    def test_c7_duplicate_id(self):
        self.start()
        self.run_cmd("phase", "1-requirements")
        self.good_requirements()
        self.patch(REQS, "| M1 | Do the thing |", "| M1 | Do the thing |\n| M1 | Again |")
        self.assertIn("is used twice", self._codes())

    def _agreed_as(self, cells):
        self.start()
        self.run_cmd("phase", "1-requirements")
        self.good_requirements()
        self.patch(REQS, "| M1 | Do the thing | `make demo` | 2026-10-08 |", cells)
        return self._codes()

    def test_c22_a_proposed_requirement_is_not_agreed(self):
        text = self._agreed_as("| M1 | Do the thing | `make demo` | proposed |")
        self.assertIn("C22", text)
        self.assertIn("not agreed", text)

    def test_c22_a_blank_agreement_is_not_agreed(self):
        self.assertIn("not agreed", self._agreed_as("| M1 | Do the thing | `make demo` |  |"))

    def test_c22_needs_how_it_is_accepted(self):
        self.assertIn("accepted", self._agreed_as("| M1 | Do the thing |  | 2026-10-08 |"))

    def test_c22_a_fix_needs_no_agreement(self):
        self.assertNotIn("C22", self._agreed_as("| M1 | Do the thing | `make demo` | fix |"))

    def test_c22_needs_the_columns(self):
        self.assertIn("no Accepted by", self._agreed_as("| M1 | Do the thing |"))

    def test_c22_does_not_apply_to_a_format_1_build(self):
        self.start()
        self.run_cmd("phase", "1-requirements")
        self.good_requirements()
        self.patch(REQS, "| M1 | Do the thing | `make demo` | 2026-10-08 |", "| M1 | Do the thing |")
        fm, body = state.read(STATE)
        del fm["format"]
        state.write(STATE, fm, body)
        self.assertNotIn("C22", self._codes())

    def test_c8_empty_wont_have_blocks(self):
        self.start()
        self.run_cmd("phase", "1-requirements")
        self.patch(REQS, "| M1 |  |", "| M1 | Do the thing |")
        text = self._codes()
        self.assertIn("C8", text)
        self.assertIn("scope creep", text)

    def test_c8_commented_example_does_not_count(self):
        self.start()
        self.run_cmd("phase", "1-requirements")
        self.patch(REQS, "| M1 |  |", "| M1 | Do the thing |")
        self.patch(REQS, "| # | Deferred | Where it goes |\n|---|---|---|",
                   "| # | Deferred | Where it goes |\n|---|---|---|\n<!-- | W1 | x | y | -->")
        self.assertIn("C8", self._codes())

    def test_c9_design_missing_a_must(self):
        self.through_requirements()
        self.run_cmd("phase", "2-design")
        self.run_cmd("evidence", "echo proof")
        self.assertIn("C9", self._codes())

    def test_c10_design_without_evidence(self):
        self.through_requirements()
        self.run_cmd("phase", "2-design")
        self.patch(DESIGN, "| # | Satisfied by |\n|---|---|",
                   "| # | Satisfied by |\n|---|---|\n| M1 | The thing doer |")
        text = self._codes()
        self.assertIn("C10", text)

    def test_c11_undeclared_open_question(self):
        self.through_requirements()
        self.write(REQS, self.read(REQS) + "\n\nSee O7 for the rest.\n")
        self.assertIn("C11", self._codes())

    def test_c11_blocked_on_unknown_question(self):
        self.through_requirements()
        fm, body = state.read(STATE)
        fm["blocked_on"] = ["O9"]
        state.write(STATE, fm, body)
        self.assertIn("C11", self._codes())

    def test_c12_todo_in_signed_off_phase(self):
        self.through_requirements()
        self.write(REQS, self.read(REQS) + "\n\nTODO finish this.\n")
        self.assertIn("C12", self._codes())

    def test_c14_missing_brief(self):
        self.through_requirements()
        os.remove("docs/project.md")
        self.assertIn("C14", self._codes())

    def test_c26_command_that_does_not_exist(self):
        self.through_requirements()
        self.patch("docs/project.md", "| test | python3 |", "| test | ./no-such-runner |")
        self.assertIn("C26", self._codes())

    def test_c14_demands_a_test_command_once_building(self):
        self.through_design()
        self.patch("docs/project.md", "| test | python3 |", "| test | — |")
        self.run_cmd("phase", "3-development")
        self.assertIn("no test command", self._codes())

    def test_c15_broken_link(self):
        self.through_requirements()
        self.write(REQS, self.read(REQS) + "\n\n[gone](nowhere.md)\n")
        self.assertIn("C15", self._codes())

    def test_links_inside_code_spans_are_ignored(self):
        self.through_requirements()
        self.write(REQS, self.read(REQS) + "\n\nLink like `[2-design.md](2-design.md)` to a sibling.\n")
        code, text = self.run_cmd("check")
        self.assertEqual(code, 0, text)

    def test_links_inside_fenced_blocks_are_ignored(self):
        self.through_requirements()
        self.write(REQS, self.read(REQS) + "\n\n```markdown\n[gone](nowhere.md)\n```\n")
        code, text = self.run_cmd("check")
        self.assertEqual(code, 0, text)

    def test_links_inside_comments_are_ignored(self):
        self.through_requirements()
        self.write(REQS, self.read(REQS) + "\n\n<!-- [gone](nowhere.md) -->\n")
        code, text = self.run_cmd("check")
        self.assertEqual(code, 0, text)


class TestEvidence(Base):
    def test_records_a_failing_command(self):
        self.through_requirements()
        self.run_cmd("phase", "2-design")
        code, text = self.run_cmd("evidence", "exit 3")
        self.assertEqual(code, 0)
        self.assertIn("exit 3", text)
        self.assertIn("[exit 3]", self.read(DESIGN))

    def test_runs_under_bash(self):
        # A bash-only construct under /bin/sh fails mid-command and leaves side effects behind.
        self.through_requirements()
        self.run_cmd("phase", "2-design")
        self.run_cmd("evidence", "[[ 1 == 1 ]] && echo bash-ok; echo ${PIPESTATUS[0]}")
        body = self.read(DESIGN)
        self.assertIn("bash-ok", body)
        self.assertNotIn("[exit", body)

    def test_quotes_output_verbatim(self):
        self.through_requirements()
        self.run_cmd("phase", "2-design")
        self.run_cmd("evidence", "echo the-exact-string")
        body = self.read(DESIGN)
        self.assertIn("$ echo the-exact-string", body)
        self.assertIn("the-exact-string", body)
        self.assertIn("```console", body)


class TestAccepted(Base):
    def test_c18_accepted_that_is_not_a_commit(self):
        self.through_development()
        fm, body = state.read(STATE)
        fm["accepted"] = "0" * 40
        state.write(STATE, fm, body)
        self.assertIn("C18", self.run_cmd("check")[1])

    def test_c18_is_bookkeeping_not_completeness(self):
        self.through_development()
        fm, body = state.read(STATE)
        fm["accepted"] = "0" * 40
        state.write(STATE, fm, body)
        from pipeline_lib import cmd_check, layout
        problems = cmd_check.bookkeeping_only(cmd_check.validate(layout.repo_root(), BUILD))
        self.assertIn("C18", [c for c, _ in problems])


class TestSignoff(Base):
    def test_refuses_while_check_fails(self):
        self.start()
        self.run_cmd("phase", "1-requirements")
        code, text = self.run_cmd("signoff")
        self.assertEqual(code, 1)
        self.assertIn("cannot sign off", text)

    def test_records_the_phase(self):
        self.through_requirements()
        fm, _ = state.read(STATE)
        self.assertEqual(fm["signed_off"], ["1-requirements"])
        self.assertEqual(fm["status"], "signed-off")

    def test_records_who_signed(self):
        self.through_requirements()
        fm, _ = state.read(STATE)
        self.assertEqual(fm["signed_off_by"], ["1-requirements=t"])

    def test_completion_says_how_to_push_the_tags(self):
        self.through_review()
        self.publish_phase()
        self.plan_version("0.1.0-alpha", "alpha")
        self.commit()
        code, text = self.run_cmd("signoff")
        self.assertEqual(code, 0, text)
        self.assertIn("git push origin build/" + BUILD + " v0.1.0-alpha", text)
        self.assertIn("not releases", text)

    def test_is_idempotent(self):
        self.through_requirements()
        before = self.read(STATE)
        self.run_cmd("signoff")
        self.assertEqual(before, self.read(STATE))

    def test_development_signoff_refuses_a_dirty_tree_and_records_nothing(self):
        self.through_design()
        self.run_cmd("phase", "3-development")
        self.accept()
        self.log(DEV)
        before = self.read(STATE)
        code, text = self.run_cmd("signoff")
        self.assertEqual(code, 1)
        self.assertIn("not clean", text)
        self.assertIn("git add --", text)  # the refusal carries `pipeline suggest`'s output
        self.assertEqual(before, self.read(STATE), "a refused signoff must change nothing")

    def test_development_signoff_records_the_accepted_commit(self):
        self.through_design()
        self.run_cmd("phase", "3-development")
        self.accept()
        self.log(DEV)
        self.commit()
        accepted = self.head()
        code, text = self.run_cmd("signoff")
        self.assertEqual(code, 0, text)
        fm, _ = state.read(STATE)
        self.assertEqual(fm["accepted"], accepted)
        self.assertIn(accepted[:12], text)

    def test_development_signoff_needs_every_must_accepted(self):
        self.through_design()
        self.run_cmd("phase", "3-development")
        self.commit()
        code, text = self.run_cmd("signoff")
        self.assertEqual(code, 1)
        self.assertIn("C17", text)

    def test_a_pending_verdict_is_not_acceptance(self):
        self.through_design()
        self.run_cmd("phase", "3-development")
        self.accept(verdict="Not yet run")
        self.commit()
        code, text = self.run_cmd("signoff")
        self.assertEqual(code, 1)
        self.assertIn("C17", text)

    def test_final_signoff_refuses_a_dirty_tree_and_records_nothing(self):
        self.through_review()
        self.publish_phase()
        before = self.read(STATE)
        code, text = self.run_cmd("signoff")
        self.assertEqual(code, 1)
        self.assertIn("not clean", text)
        self.assertEqual(before, self.read(STATE), "a refused signoff must change nothing")

    def test_complete_build_is_tagged(self):
        self.through_review()
        self.publish_phase()
        self.commit()
        code, text = self.run_cmd("signoff")
        self.assertEqual(code, 0, text)
        tags = subprocess.run(["git", "tag", "--list"], capture_output=True, text=True).stdout
        self.assertIn("build/" + BUILD, tags)


class TestEditLog(Base):
    def test_c19_signoff_needs_an_edit_log_entry(self):
        self.start()
        self.run_cmd("phase", "1-requirements")
        self.good_requirements()
        code, text = self.run_cmd("signoff")
        self.assertEqual(code, 1)
        self.assertIn("C19", text)

    def test_every_template_has_an_edit_log(self):
        from pipeline_lib import docs, model
        for phase in model.PHASES:
            self.assertIn("## Edit log", docs.template("%s.md" % phase, {}), phase)


class TestReview(Base):
    def test_review_signoff_needs_a_final_acceptance_test(self):
        self.through_development()
        self.review(acceptance=False)
        self.commit()
        code, text = self.run_cmd("signoff")
        self.assertEqual(code, 1)
        self.assertIn("C20", text)

    def test_a_pending_final_acceptance_is_not_acceptance(self):
        self.through_development()
        self.review(verdict="Not yet run")
        self.commit()
        code, text = self.run_cmd("signoff")
        self.assertEqual(code, 1)
        self.assertIn("C20", text)

    def test_review_signoff_needs_next_steps(self):
        self.through_development()
        self.review(next_steps=False)
        self.commit()
        code, text = self.run_cmd("signoff")
        self.assertEqual(code, 1)
        self.assertIn("Next steps", text)

    def test_review_signoff_refuses_a_dirty_tree(self):
        self.through_development()
        self.review()
        code, text = self.run_cmd("signoff")
        self.assertEqual(code, 1)
        self.assertIn("not clean", text)

    def test_review_does_not_complete_the_build(self):
        self.through_review()
        tags = subprocess.run(["git", "tag", "--list"], capture_output=True, text=True).stdout
        self.assertNotIn("build/" + BUILD, tags)
        fm, _ = state.read(STATE)
        self.assertEqual(fm["next"], "advance to 5-publish")


class TestRequirementsMet(Base):
    def test_c24_every_requirement_needs_a_row(self):
        self.through_development()
        self.review(met=None)
        text = self.run_cmd("check")[1]
        self.assertIn("C24", text)
        self.assertIn("M1 has no row", text)

    def test_c24_needs_a_verdict_now(self):
        self.through_development()
        self.review(met="Not yet run")
        self.assertIn("no verdict for the build as reviewed", self.run_cmd("check")[1])

    def test_c24_a_met_build_passes(self):
        self.through_development()
        self.review()
        self.assertNotIn("C24", self.run_cmd("check")[1])

    def test_c25_what_review_owes_publish_must_be_install_tested(self):
        self.through_development()
        self.review(owed="Install from the notes alone")
        self.commit()
        self.run_cmd("signoff")
        self.publish_phase()
        self.assertIn("install test has no row", self.run_cmd("check")[1])
        self.patch(PUBLISH, "| # | Check | Result |\n|---|---|---|",
                   "| # | Check | Result |\n|---|---|---|\n| 1 | M1 from the notes | Pass |")
        self.assertNotIn("C25", self.run_cmd("check")[1])

    def test_c25_nothing_owed_needs_nothing(self):
        self.through_review()
        self.publish_phase()
        self.assertNotIn("C25", self.run_cmd("check")[1])


class TestPublish(Base):
    def test_release_is_still_out_of_scope(self):
        self.start()
        code, text = self.run_cmd("phase", "release")
        self.assertEqual(code, 1)
        self.assertIn("out of scope", text)

    def test_nothing_to_publish_completes_without_a_version(self):
        self.through_review()
        self.publish_phase()
        self.commit()
        code, text = self.run_cmd("signoff")
        self.assertEqual(code, 0, text)
        tags = subprocess.run(["git", "tag", "--list"], capture_output=True, text=True).stdout
        self.assertIn("build/" + BUILD, tags)
        self.assertNotIn("v", [t[0] for t in tags.split()])

    def test_a_project_that_publishes_needs_a_version_and_stage(self):
        self.through_review()
        self.patch("docs/project.md", "| publish | — |", "| publish | python3 |")
        self.publish_phase()
        fm, body = state.read(STATE)
        del fm["version"]
        state.write(STATE, fm, body)
        self.commit()
        code, text = self.run_cmd("signoff")
        self.assertEqual(code, 1)
        self.assertIn("C21", text)

    def test_publish_tags_the_version(self):
        self.through_review()
        self.patch("docs/project.md", "| publish | — |", "| publish | python3 |")
        self.publish_phase()
        fm, body = state.read(STATE)
        fm["version"] = "0.1.0-alpha.1"
        fm["stage"] = "alpha"
        state.write(STATE, fm, body)
        self.commit()
        code, text = self.run_cmd("signoff")
        self.assertEqual(code, 0, text)
        tags = subprocess.run(["git", "tag", "--list"], capture_output=True, text=True).stdout
        self.assertIn("build/" + BUILD, tags)
        self.assertIn("v0.1.0-alpha.1", tags)

    def test_c21_is_history_once_publish_is_signed_off(self):
        self.through_review()
        self.publish_phase()
        self.commit()
        self.run_cmd("signoff")
        self.patch("docs/project.md", "| publish | — |", "| publish | python3 |")
        code, text = self.run_cmd("check")
        self.assertNotIn("C21", text)

    def test_version_none_publishes_nothing_of_its_own(self):
        self.through_review()
        self.patch("docs/project.md", "| publish | — |", "| publish | python3 |")
        self.publish_phase()
        fm, body = state.read(STATE)
        fm["version"] = "none"
        state.write(STATE, fm, body)
        self.commit()
        code, text = self.run_cmd("signoff")
        self.assertEqual(code, 0, text)
        tags = subprocess.run(["git", "tag", "--list"], capture_output=True, text=True).stdout
        self.assertNotIn("vnone", tags)

    def test_c21_a_published_version_is_never_reused(self):
        self.through_review()
        self.publish_phase()
        subprocess.run(["git", "tag", "v0.1.0"], check=True)
        fm, body = state.read(STATE)
        fm["version"] = "0.1.0"
        fm["stage"] = "alpha"
        state.write(STATE, fm, body)
        self.assertIn("already tagged", self.run_cmd("check")[1])

    def test_c21_stage_must_be_alpha_beta_or_full(self):
        self.through_review()
        self.publish_phase()
        fm, body = state.read(STATE)
        fm["version"] = "0.1.0"
        fm["stage"] = "gamma"
        state.write(STATE, fm, body)
        self.assertIn("C21", self.run_cmd("check")[1])


class TestVersions(Base):
    def test_c23_design_plans_a_version(self):
        self.through_requirements()
        self.run_cmd("phase", "2-design")
        self.assertIn("no version planned", self.run_cmd("check")[1])

    def test_c23_a_version_needs_a_stage(self):
        self.through_requirements()
        self.run_cmd("phase", "2-design")
        self.plan_version("0.2.0-alpha")
        self.assertIn("has no stage", self.run_cmd("check")[1])

    def test_c23_none_is_a_plan(self):
        self.through_requirements()
        self.run_cmd("phase", "2-design")
        self.plan_version()
        self.assertNotIn("C23", self.run_cmd("check")[1])

    def test_no_versions_file_for_a_project_that_does_not_publish(self):
        self.through_design()
        self.run_cmd("index")
        self.assertFalse(os.path.exists(VERSIONS))

    def test_versions_file_groups_builds_and_keeps_the_scheme(self):
        self.through_review()
        self.patch("docs/project.md", "| publish | — |", "| publish | python3 |")
        self.publish_phase()
        self.plan_version("0.1.0-alpha", "alpha")
        self.commit()
        self.run_cmd("signoff")
        self.run_cmd("new", "second")
        self.run_cmd("index")
        text = self.read(VERSIONS)
        self.assertIn("| 0.1.0-alpha | alpha | [%s](%s/0-build.md) | v0.1.0-alpha | "
                      "published |" % (ID, BUILD), text)
        self.assertIn("| — | — | [%s](%s.second/0-build.md) | — | not in a version yet |"
                      % (ID2, ID2), text)
        self.assertIn("## Version numbering scheme", text)
        self.patch(VERSIONS, "## Version numbering scheme", "## Our own scheme")
        self.run_cmd("index")
        self.assertIn("## Our own scheme", self.read(VERSIONS))

    def test_a_planned_version_is_not_published(self):
        self.through_requirements()
        self.run_cmd("phase", "2-design")
        self.plan_version("0.2.0-beta", "beta")
        self.run_cmd("index")
        self.assertIn("| 0.2.0-beta | beta | [%s](%s/0-build.md) | — | planned | — |" % (ID, BUILD),
                      self.read(VERSIONS))


class TestFormat(Base):
    def old_build(self):
        """A format 1 build, as an earlier version of the templates wrote it."""
        self.through_design()
        self.patch(DESIGN, "### Feature plan", "### Slice plan")
        self.patch(DESIGN, "### Version\n", "### Retired heading\n")
        fm, body = state.read(STATE)
        del fm["format"]
        state.write(STATE, fm, body)

    def test_renames_and_adds_sections_without_touching_prose(self):
        self.old_build()
        self.patch(DESIGN, "### Data\n", "### Data\n\nWe keep it in one file.\n")
        code, text = self.run_cmd("format")
        self.assertEqual(code, 0, text)
        design = self.read(DESIGN)
        self.assertIn("renamed ### Slice plan -> Feature plan", text)
        self.assertEqual(design.count("### Feature plan"), 1)
        self.assertNotIn("Slice plan", design)
        self.assertIn("### Version\n\n_Not recorded: added by pipeline format._", design)
        self.assertIn("We keep it in one file.", design)
        self.assertIn("### Retired heading", design, "an unknown section is kept")
        self.assertLess(design.index("### What this build retires"), design.index("### Version"))

    def test_optional_sections_are_not_added(self):
        self.old_build()
        self.patch(DESIGN, "### User interface / front end\n", "")
        self.run_cmd("format")
        self.assertNotIn("User interface", self.read(DESIGN))

    def test_unknown_sections_stay_after_the_one_they_followed(self):
        self.old_build()
        self.patch(DESIGN, "## Edit log\n", "## Edit log\n\n- **2026-10-08** — x\n\n## Notes\n\nmine\n")
        self.run_cmd("format")
        design = self.read(DESIGN)
        self.assertLess(design.index("## Edit log"), design.index("## Notes"))
        self.assertLess(design.index("## Notes"), design.index("## Evidence"))

    def test_sections_are_put_in_template_order(self):
        self.through_design()
        self.write(DESIGN, self.read(DESIGN).replace("## Edit log", "## Swap")
                   .replace("## Evidence", "## Edit log").replace("## Swap", "## Evidence"))
        code, text = self.run_cmd("format")
        self.assertIn("template order", text)
        design = self.read(DESIGN)
        self.assertLess(design.index("## Edit log"), design.index("## Evidence"))

    def test_running_twice_changes_nothing(self):
        self.old_build()
        self.run_cmd("format")
        before = {p: self.read(p) for p in (STATE, REQS, DESIGN)}
        code, text = self.run_cmd("format")
        self.assertIn("already in the current layout", text)
        self.assertEqual(before, {p: self.read(p) for p in before})

    def test_dry_run_writes_nothing(self):
        self.old_build()
        before = self.read(DESIGN)
        code, text = self.run_cmd("format", "--dry-run")
        self.assertIn("renamed", text)
        self.assertEqual(before, self.read(DESIGN))

    def test_upgrade_moves_the_build_to_the_current_format(self):
        from pipeline_lib import model
        self.old_build()
        self.run_cmd("format")
        self.assertNotIn("format", state.read(STATE)[0])
        self.assertIn("pipeline format " + BUILD + " --upgrade", self.run_cmd("status")[1])
        self.run_cmd("format", "--upgrade")
        self.assertEqual(state.read(STATE)[0]["format"], str(model.FORMAT))
        self.assertNotIn("older format", self.run_cmd("status")[1])


class TestModels(Base):
    def test_signoff_says_to_start_the_next_phase_in_a_fresh_session(self):
        self.through_requirements()
        self.run_cmd("phase", "2-design")
        self.plan_version()
        self.patch(DESIGN, "| # | Satisfied by |\n|---|---|",
                   "| # | Satisfied by |\n|---|---|\n| M1 | The thing doer |")
        self.run_cmd("evidence", "echo proof")
        self.log(DESIGN)
        code, text = self.run_cmd("signoff")
        self.assertEqual(code, 0, text)
        self.assertIn("fresh session", text)
        self.assertIn("claude --model sonnet", text)

    def test_phase_names_its_recommended_model(self):
        self.through_design()
        code, text = self.run_cmd("phase", "3-development")
        self.assertEqual(code, 0, text)
        self.assertIn("model: sonnet", text)


class TestStateRoundTrip(Base):
    def test_body_is_preserved_byte_for_byte(self):
        self.start()
        fm, body = state.read(STATE)
        state.write(STATE, fm, body)
        fm2, body2 = state.read(STATE)
        self.assertEqual(body, body2)

    def test_unclosed_front_matter_is_an_error(self):
        self.write("x.md", "---\nbuild: a\n")
        with self.assertRaises(state.StateError):
            state.parse(self.read("x.md"))


class TestProject(Base):
    def test_reads_a_fact(self):
        self.start()
        code, text = self.run_cmd("project", "test")
        self.assertEqual(code, 0)
        self.assertIn("python3", text)

    def test_blank_fact_is_a_failure(self):
        self.start()
        code, text = self.run_cmd("project", "lint")
        self.assertEqual(code, 1)
        self.assertIn("none", text)


class TestCandidates(Base):
    def test_nothing_finished_means_no_candidates(self):
        self.through_requirements()
        code, text = self.run_cmd("candidates")
        self.assertEqual(code, 0)
        self.assertIn("no finished build", text)

    def test_quotes_what_the_last_build_left_and_skips_what_is_settled(self):
        self.through_review()
        self.patch(REQS, "| W1 | Other thing | Build 02 |",
                   "| W1 | Other thing | Build 02 |\n| W2 | Bulk delete | Dropped: unnecessary |")
        self.publish_phase()
        self.commit()
        self.run_cmd("signoff")
        code, text = self.run_cmd("candidates")
        self.assertEqual(code, 0, text)
        self.assertIn("01 W1  Other thing -> Build 02", text)
        self.assertNotIn("Bulk delete", text)
        self.assertIn("Build 02: the next thing.", text)


class TestNext(Base):
    def test_sets_and_is_idempotent(self):
        self.start()
        self.run_cmd("next", "The developer reviews the M4 split")
        fm, _ = state.read(STATE)
        self.assertEqual(fm["next"], "The developer reviews the M4 split")
        code, text = self.run_cmd("next", "The developer reviews the M4 split")
        self.assertEqual(code, 0)
        self.assertIn("already reads", text)

    def test_refuses_empty(self):
        self.start()
        code, _ = self.run_cmd("next", "   ")
        self.assertEqual(code, 1)


class TestGateSeverity(Base):
    """The hook must not block a phase for being unfinished; only signoff demands completeness."""

    def test_unfinished_phase_has_no_bookkeeping_problems(self):
        self.start()
        self.run_cmd("phase", "1-requirements")
        from pipeline_lib import cmd_check, layout
        problems = cmd_check.validate(layout.repo_root(), BUILD)
        self.assertTrue(problems, "an unfilled requirements document should fail check")
        self.assertEqual(cmd_check.bookkeeping_only(problems), [],
                         "nothing about an unfilled document is bookkeeping drift")

    def test_real_drift_is_always_blocking(self):
        self.start()
        self.patch(STATE, "build: " + BUILD, "build: 09-wrong")
        from pipeline_lib import cmd_check, layout
        problems = cmd_check.bookkeeping_only(cmd_check.validate(layout.repo_root(), BUILD))
        self.assertIn("C2", [c for c, _ in problems])

    def test_signoff_still_demands_completeness(self):
        self.start()
        self.run_cmd("phase", "1-requirements")
        code, text = self.run_cmd("signoff")
        self.assertEqual(code, 1)
        self.assertIn("C8", text)


class TestAbandon(Base):
    """Abandoning keeps the build's documents and puts its code back as it was before it began."""

    def begin(self):
        """A project with code, then a build that changes code and documents."""
        os.makedirs("src", exist_ok=True)
        self.write("src/app.py", "old\n")
        self.write("src/gone.py", "kept until the build\n")
        self.commit()
        self.through_requirements()
        self.commit()
        self.base = subprocess.run(["git", "rev-parse", "HEAD~1"], capture_output=True,
                                   text=True, check=True).stdout.strip()
        self.write("src/app.py", "new\n")
        self.write("src/added.py", "new file\n")
        os.remove("src/gone.py")
        self.write("docs/research.md", "findings\n")
        self.write("README.md", "about the new thing\n")
        self.commit()

    def test_rolls_back_code_and_keeps_documents(self):
        self.begin()
        code, text = self.run_cmd("abandon")
        self.assertEqual(code, 0, text)
        self.assertEqual(self.read("src/app.py"), "old\n")
        self.assertFalse(os.path.exists("src/added.py"))
        self.assertEqual(self.read("src/gone.py"), "kept until the build\n")
        self.assertEqual(self.read("docs/research.md"), "findings\n")
        self.assertEqual(self.read("README.md"), "about the new thing\n")
        self.assertTrue(os.path.exists(REQS))

    def test_records_the_abandonment_and_what_was_rolled_back(self):
        self.begin()
        head = self.head()
        self.run_cmd("abandon")
        fm, _ = state.read(STATE)
        self.assertEqual(fm["status"], "abandoned")
        self.assertEqual(fm["rolled_back"], "%s..%s" % (self.base, head))

    def test_leaves_the_rollback_staged_for_one_commit(self):
        self.begin()
        self.run_cmd("abandon")
        staged = subprocess.run(["git", "diff", "--cached", "--name-only"], capture_output=True,
                                text=True, check=True).stdout.split()
        self.assertEqual(sorted(staged), ["src/added.py", "src/app.py", "src/gone.py"])

    def test_dry_run_lists_and_changes_nothing(self):
        self.begin()
        code, text = self.run_cmd("abandon", "--dry-run")
        self.assertEqual(code, 0, text)
        self.assertIn("roll back M src/app.py", text)
        self.assertIn("keep      A docs/research.md", text)
        self.assertEqual(self.read("src/app.py"), "new\n")
        self.assertEqual(state.read(STATE)[0]["status"], "signed-off")

    def test_keep_spares_a_path(self):
        self.begin()
        self.run_cmd("abandon", "--keep", "src/added.py")
        self.assertTrue(os.path.exists("src/added.py"))
        self.assertEqual(self.read("src/app.py"), "old\n")

    def test_refuses_a_dirty_tree(self):
        self.begin()
        self.write("src/app.py", "uncommitted\n")
        code, text = self.run_cmd("abandon")
        self.assertEqual(code, 1)
        self.assertIn("not clean", text)
        self.assertEqual(state.read(STATE)[0]["status"], "signed-off")

    def test_refuses_a_complete_build(self):
        self.through_review()
        self.publish_phase()
        self.commit()
        self.run_cmd("signoff")
        code, text = self.run_cmd("abandon", BUILD)
        self.assertEqual(code, 1)
        self.assertIn("complete", text)

    def test_is_idempotent(self):
        self.begin()
        self.run_cmd("abandon")
        self.commit()
        code, text = self.run_cmd("abandon", BUILD)
        self.assertEqual(code, 0)
        self.assertIn("already abandoned", text)

    def test_unagreed_requirements_no_longer_fail_check(self):
        self.start()
        self.run_cmd("phase", "1-requirements")
        self.good_requirements()
        self.patch(REQS, "| `make demo` | 2026-10-08 |", "| `make demo` | proposed |")
        self.commit()
        self.run_cmd("abandon")
        code, text = self.run_cmd("check", BUILD)
        self.assertEqual(code, 0, text)

    def test_drift_in_an_abandoned_build_still_fails_check(self):
        self.begin()
        self.run_cmd("abandon")
        self.patch(STATE, "build: " + BUILD, "build: 09-wrong")
        code, text = self.run_cmd("check", BUILD)
        self.assertIn("C2", text)

    def test_cannot_advance_or_sign_off_an_abandoned_build(self):
        self.begin()
        self.run_cmd("abandon")
        self.assertEqual(self.run_cmd("phase", "2-design", BUILD)[0], 1)
        self.assertEqual(self.run_cmd("signoff", BUILD)[0], 1)

    def test_an_abandoned_build_is_in_no_version(self):
        self.begin()
        self.run_cmd("abandon")
        self.run_cmd("index")
        if os.path.exists(VERSIONS):
            self.assertNotIn("[%s]" % ID, self.read(VERSIONS))


class TestBrownfield(Base):
    def test_existing_development_readme_prose_survives(self):
        os.makedirs("docs/development", exist_ok=True)
        self.write("docs/development/README.md", "# Development\n\nTeam notes that must survive.\n")
        self.run_cmd("new", "thing")
        text = self.read("docs/development/README.md")
        self.assertIn("Team notes that must survive.", text)
        self.assertIn(BUILD, text)

    def test_existing_brief_is_not_overwritten(self):
        os.makedirs("docs", exist_ok=True)
        self.write("docs/project.md", "# Mine\n\n| Fact | Value |\n|---|---|\n| test | make test |\n")
        self.run_cmd("new", "thing")
        self.assertIn("make test", self.read("docs/project.md"))
        self.assertNotIn("Ground rules", self.read("docs/project.md"))


class TestIdempotence(Base):
    def test_second_run_of_everything_changes_nothing(self):
        self.through_design()
        self.run_cmd("index")
        self.commit()
        for argv in (["index"], ["check"], ["status"], ["project"], ["signoff"]):
            self.run_cmd(*argv)
        dirty = subprocess.run(["git", "status", "--porcelain"],
                               capture_output=True, text=True).stdout.strip()
        self.assertEqual(dirty, "", "second run was not idempotent:\n%s" % dirty)


class TestBuildId(Base):
    def test_parses_both_forms(self):
        self.assertEqual(build_id.parse("ST261019.dev-lewis.01.tutor-121"),
                         ("ST261019.dev-lewis.01", "tutor-121"))
        self.assertEqual(build_id.parse("01-thing"), ("01", "thing"))
        # the hyphen form used until 21 October 2026 is still read, never renamed
        self.assertEqual(build_id.parse("ST261019.recognition.01-recognition"),
                         ("ST261019.recognition.01", "recognition"))
        self.assertIsNone(build_id.parse("thing"))

    def test_branch_names_are_made_safe(self):
        self.assertEqual(build_id.safe_branch("feature/X_y"), "feature-x-y")
        self.assertEqual(build_id.safe_branch("Dev_Lewis--Tutor121"), "dev-lewis-tutor121")

    def test_sorts_by_date_then_initials_with_legacy_first(self):
        names = ["ZZ261020.main.01.b", "AA261021.main.01.c", "01-legacy",
                 "ST261019.master.10.z", "ST261019.master.02-a"]
        self.assertEqual(sorted(names, key=build_id.sort_key),
                         ["01-legacy", "ST261019.master.02-a", "ST261019.master.10.z",
                          "ZZ261020.main.01.b", "AA261021.main.01.c"])

    def test_initials_come_from_the_name_unless_overridden(self):
        subprocess.run(["git", "config", "user.name", "Scott Turner"], check=True)
        self.assertEqual(build_id.initials(".")[0], "ST")
        subprocess.run(["git", "config", "pipeline.initials", "stu"], check=True)
        self.run_cmd("new", "thing")
        self.assertEqual(layout.builds(layout.repo_root()), ["STU%s.main.01.thing" % TODAY])

    def test_the_branch_is_part_of_the_id(self):
        subprocess.run(["git", "checkout", "-q", "-b", "feature/Login_Page"], check=True)
        self.run_cmd("new", "thing")
        self.assertEqual(layout.builds(layout.repo_root()),
                         ["T%s.feature-login-page.01.thing" % TODAY])

    def test_detached_head_is_refused(self):
        self.run_cmd("new", "thing")
        self.commit()
        subprocess.run(["git", "checkout", "-q", "--detach"], check=True)
        code, text = self.run_cmd("new", "other")
        self.assertEqual(code, 1)
        self.assertIn("detached", text)

    def test_id_previews_without_creating_anything(self):
        code, text = self.run_cmd("id")
        self.assertEqual(code, 0)
        self.assertIn(ID, text)
        self.assertEqual(layout.builds(layout.repo_root()), [])
        self.run_cmd("new", "thing")
        self.assertIn(ID2, self.run_cmd("id")[1])
        self.assertIn("branch    main", self.run_cmd("id", "--parse", BUILD)[1])

    def test_a_legacy_build_still_runs(self):
        self.start()
        os.rename(os.path.dirname(STATE), "docs/development/01-thing")
        self.patch("docs/development/01-thing/0-build.md", "build: " + BUILD, "build: 01-thing")
        self.assertIn("01-thing", self.run_cmd("status")[1])
        self.assertEqual(self.run_cmd("phase", "1-requirements")[0], 0)
        self.assertIn("# Build 01 ", self.read("docs/development/01-thing/1-requirements.md"))


class TestOwner(Base):
    def as_user(self, name):
        subprocess.run(["git", "config", "user.name", name], check=True)

    def test_new_records_the_owner(self):
        self.start()
        self.assertEqual(state.read(STATE)[0]["owner"], "t")

    def test_current_build_prefers_my_own(self):
        self.start()
        self.as_user("Lewis Jones")
        self.run_cmd("new", "theirs")
        self.as_user("t")
        self.assertEqual(layout.current_build(layout.repo_root()), BUILD)


class TestDeploy(Base):
    """A service someone puts live: no stage, often no version, and a go-live done by hand."""

    def deploys(self):
        self.patch("docs/project.md", "| delivery | — |", "| delivery | deploy |")
        self.patch("docs/project.md", "| publish | — |",
                   "| publish | manual: the developer publishes to the live server |")

    def test_a_manual_step_is_not_looked_for_on_this_machine(self):
        self.start()
        self.deploys()
        self.assertNotIn("C26", self.run_cmd("check")[1])

    def test_delivery_is_a_known_word(self):
        self.start()
        self.patch("docs/project.md", "| delivery | — |", "| delivery | ship it |")
        self.assertIn("C14", self.run_cmd("check")[1])

    def test_a_deployed_build_completes_with_no_version_and_no_stage(self):
        self.through_review()
        self.deploys()
        self.publish_phase()
        self.commit()
        code, text = self.run_cmd("signoff")
        self.assertEqual(code, 0, text)
        tags = subprocess.run(["git", "tag", "--list"], capture_output=True, text=True).stdout
        self.assertIn("build/" + BUILD, tags)

    def test_a_deployed_version_needs_no_stage(self):
        self.through_requirements()
        self.deploys()
        self.run_cmd("phase", "2-design")
        self.plan_version("2026.10.19")
        self.assertNotIn("C23", self.run_cmd("check")[1])

    def test_the_live_check_pays_what_review_owes(self):
        self.through_development()
        self.deploys()
        self.review(owed="Reachable on the live site")
        self.commit()
        self.run_cmd("signoff")
        self.publish_phase()
        self.assertIn("live check has no row", self.run_cmd("check")[1])
        self.patch(PUBLISH, "| # | Check | Result |\n|---|---|---|",
                   "| # | Check | Result |\n|---|---|---|\n| 1 | M1 on the live site | Pass |")
        self.assertNotIn("C25", self.run_cmd("check")[1])

    def test_an_install_test_heading_still_counts(self):
        self.through_development()
        self.review(owed="Install from the notes alone")
        self.commit()
        self.run_cmd("signoff")
        self.publish_phase()
        self.patch(PUBLISH, "## Delivery test", "## Install test")
        self.patch(PUBLISH, "| # | Check | Result |\n|---|---|---|",
                   "| # | Check | Result |\n|---|---|---|\n| 1 | M1 from the notes | Pass |")
        self.assertNotIn("C25", self.run_cmd("check")[1])

    def test_format_renames_the_old_publish_headings(self):
        self.through_review()
        self.publish_phase()
        self.patch(PUBLISH, "## Delivery test", "## Install test")
        self.patch(PUBLISH, "## What was delivered", "## Distributable")
        self.run_cmd("format")
        text = self.read(PUBLISH)
        self.assertIn("## Delivery test", text)
        self.assertIn("## What was delivered", text)
        self.assertNotIn("## Install test", text)


class TestTeam(Base):
    def as_user(self, name):
        subprocess.run(["git", "config", "user.name", name], check=True)

    def test_the_gate_leaves_a_teammates_build_to_them(self):
        from pipeline_lib import cmd_check
        self.start()
        self.run_cmd("phase", "1-requirements")
        self.as_user("Lewis Jones")
        self.run_cmd("new", "theirs")
        root = layout.repo_root()
        theirs = [b for b in layout.builds(root) if b.endswith(".theirs")][0]
        self.patch(layout.state_path(root, theirs), "build: " + theirs, "build: 09-wrong")
        self.assertEqual(cmd_check.gate(root, "t"), [])
        self.assertIn(theirs, [b for b, _, _ in cmd_check.gate(root, "Lewis Jones")])

    def test_the_gate_ignores_a_tool_missing_from_this_machine(self):
        from pipeline_lib import cmd_check
        self.start()
        self.run_cmd("phase", "1-requirements")
        self.patch("docs/project.md", "| test | python3 |", "| test | ./no-such-runner |")
        self.assertIn("C26", self.run_cmd("check")[1])
        self.assertEqual(cmd_check.gate(layout.repo_root(), "t"), [])

    def test_a_squash_merge_explains_a_missing_accepted_commit(self):
        self.through_development()
        fm, body = state.read(STATE)
        fm["accepted"] = "0" * 40
        state.write(STATE, fm, body)
        self.assertIn("C18", self.run_cmd("check")[1])
        self.patch("docs/project.md", "| merge | — |", "| merge | squash |")
        self.assertNotIn("C18", self.run_cmd("check")[1])

    def test_a_reopened_phase_keeps_one_signer(self):
        self.through_development()
        self.run_cmd("phase", "3-development", "--reopen")
        self.commit()
        self.run_cmd("signoff")
        signers = [e for e in state.read(STATE)[0]["signed_off_by"]
                   if e.startswith("3-development=")]
        self.assertEqual(signers, ["3-development=t"])

    def test_signoff_notes_a_signer_who_is_not_the_owner(self):
        self.start()
        self.run_cmd("phase", "1-requirements")
        self.good_requirements()
        self.log(REQS)
        self.as_user("Lewis Jones")
        code, text = self.run_cmd("signoff")
        self.assertEqual(code, 0, text)
        self.assertIn("owned by t", text)

    def test_completing_off_main_says_so_and_names_the_remote(self):
        self.through_review()
        self.patch("docs/project.md", "| main | — |", "| main | master |")
        self.publish_phase()
        subprocess.run(["git", "remote", "add", "upstream", "https://example.invalid/x.git"],
                       check=True)
        self.commit()
        code, text = self.run_cmd("signoff")
        self.assertEqual(code, 0, text)
        self.assertIn("main branch is master but this is main", text)
        self.assertIn("git push upstream build/" + BUILD, text)

    def test_abandon_keeps_a_file_a_teammate_also_changed(self):
        TestAbandon.begin(self)
        self.write("src/app.py", "a teammate's fix\n")
        subprocess.run(["git", "add", "-A"], check=True)
        subprocess.run(["git", "-c", "user.name=Lewis Jones", "commit", "-qm", "fix"], check=True)
        code, text = self.run_cmd("abandon", "--dry-run")
        self.assertIn("shared    M src/app.py", text)
        self.assertIn("roll back A src/added.py", text)

    def test_abandon_keeps_a_file_merged_in_from_another_branch(self):
        TestAbandon.begin(self)
        subprocess.run(["git", "checkout", "-q", "-b", "side"], check=True)
        self.write("src/added.py", "changed on another branch\n")
        self.commit()
        subprocess.run(["git", "checkout", "-q", "main"], check=True)
        subprocess.run(["git", "merge", "-q", "--no-ff", "-m", "merge side", "side"], check=True)
        text = self.run_cmd("abandon", "--dry-run")[1]
        self.assertIn("shared    A src/added.py", text)
        self.assertIn("roll back M src/app.py", text)


class TestSuggest(Base):
    """`suggest` reads git and prints a commit for the developer to run; it never makes one."""

    HISTORY = ["Jupiter - Metis - New message category", "Merge branch 'develop' into Dev-Lewis",
               "Jupiter - StudentPortal - Update NEA Appeal form", "Add pipeline project doc",
               "Jupiter - Student portal - update Appeals form", "Jupiter - Metis - BoT Patch"]

    def history(self, subjects=None):
        self.write("seed.txt", "seed\n")
        for subject in (subjects or self.HISTORY)[::-1]:  # oldest first
            subprocess.run(["git", "add", "-A"], check=True)
            subprocess.run(["git", "commit", "-q", "--allow-empty", "-m", subject], check=True)

    def write(self, path, text):
        os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
        super().write(path, text)

    def git_state(self):
        log = subprocess.run(["git", "log", "--format=%H"], capture_output=True, text=True).stdout
        status = subprocess.run(["git", "status", "--porcelain"], capture_output=True,
                                text=True).stdout
        staged = subprocess.run(["git", "diff", "--cached"], capture_output=True, text=True).stdout
        return log, status, staged

    def test_clean_tree_has_nothing_to_commit(self):
        self.history()
        code, text = self.run_cmd("suggest")
        self.assertEqual(code, 0)
        self.assertIn("nothing to commit", text)

    def test_message_follows_the_history_and_names_the_app(self):
        self.history()
        self.write("Metis/Controllers/A.cs", "x\n")
        self.write("StudentPortal/Views/B.cshtml", "y\n")
        code, text = self.run_cmd("suggest")
        self.assertEqual(code, 0)
        self.assertIn("Jupiter - <App> - <what changed>", text)
        self.assertIn("4 of the last 6 commits follow it", text)
        self.assertIn("git commit -m 'Jupiter - Metis - <what changed>'", text)
        # the history sometimes wrote "Student portal"; the commonest spelling wins
        self.assertIn("git commit -m 'Jupiter - StudentPortal - <what changed>'", text)
        self.assertIn("git add -- Metis/Controllers/A.cs", text)

    def test_the_brief_wins_over_the_history(self):
        self.history()
        self.run_cmd("new", "thing")
        self.patch("docs/project.md", "| commits | — |", "| commits | `[<Area>] <what changed>` |")
        self.write("Metis/A.cs", "x\n")
        text = self.run_cmd("suggest")[1]
        self.assertIn("from the brief's `commits` fact", text)
        self.assertIn("git commit -m '[Metis] <what changed>'", text)

    def test_docs_code_and_other_builds_are_kept_apart(self):
        self.history()
        self.write("docs/development/%s/1-requirements.md" % BUILD, "mine\n")
        self.write("docs/development/ZZ261020.main.01.theirs/0-build.md", "theirs\n")
        self.write("docs/development/README.md", "index\n")
        self.write("Ganymede/Lib.cs", "g\n")
        self.write("Metis/Code.cs", "m\n")
        os.makedirs("docs/development/%s" % BUILD, exist_ok=True)
        text = self.run_cmd("suggest", "--build", BUILD)[1]
        self.assertIn("commit 1 of 3: Ganymede", text)
        self.assertIn("commit 2 of 3: Metis", text)
        self.assertIn("commit 3 of 3: build documents", text)
        self.assertIn("'Jupiter - Docs - <what changed>'", text)
        self.assertIn("docs/development/README.md", text.split("commit 3 of 3")[1])
        unclear = text.split("check before committing")[1]
        self.assertIn("another build's documents", unclear)
        self.assertIn("ZZ261020.main.01.theirs/0-build.md", unclear)

    def test_run_time_output_is_listed_not_suggested(self):
        self.history()
        self.write("Metis/bin/Debug/x.dll", "bin\n")
        self.write("Metis/Code.cs", "m\n")
        text = self.run_cmd("suggest")[1]
        head, tail = text.split("check before committing")
        self.assertNotIn("bin/Debug", head)
        self.assertIn("Metis/bin/Debug/x.dll", tail)

    def test_no_history_falls_back_to_a_plain_subject(self):
        self.write("a.txt", "a\n")
        text = self.run_cmd("suggest")[1]
        self.assertIn("no convention found in 0 commits", text)
        self.assertIn("git commit -m '<what changed>'", text)

    def test_all_lists_everything_in_one_commit(self):
        self.history()
        self.write("Metis/A.cs", "x\n")
        self.write("Ganymede/B.cs", "y\n")
        text = self.run_cmd("suggest", "--all")[1]
        self.assertIn("commit 1 of 1", text)
        self.assertNotIn("commit 2", text)

    def test_suggesting_changes_nothing(self):
        self.history()
        self.write("Metis/A.cs", "x\n")
        self.write("seed.txt", "edited\n")
        before = self.git_state()
        self.run_cmd("suggest")
        self.run_cmd("suggest", "--all")
        self.assertEqual(self.git_state(), before)

    def test_git_is_only_read(self):
        from pipeline_lib import gitread
        for verb in ("commit", "add", "push", "tag", "reset", "checkout", "stash", "merge"):
            with self.assertRaises(gitread.NotReadOnly):
                gitread.read(".", verb)
        with open(os.path.join(os.path.dirname(gitread.__file__), "cmd_suggest.py"),
                  encoding="utf-8") as fh:
            source = fh.read()
        self.assertNotIn("subprocess", source)  # every git call goes through the allow-list


def member(phase="5-publish", status="awaiting-version", version="2026-11-02", review=True):
    """A build's front matter as the precheck reads it, without a repository."""
    signed = ["1-requirements", "2-design", "3-development"] + (["4-review"] if review else [])
    return {"phase": phase, "status": status, "version": version, "signed_off": signed}


class TestPrecheckRules(unittest.TestCase):
    """The go-live precheck on plain data: no git, no files (design: versions.py stays pure)."""

    V = "2026-11-02"

    def check(self, working, at_commit, text=""):
        from pipeline_lib import versions
        return versions.precheck(self.V, working, at_commit, text, "abc1234")

    def test_a_ready_version_passes(self):
        working = {"A": member(), "B": member()}
        self.assertEqual(self.check(working, dict(working)), [])

    def test_a_member_still_in_development_is_named(self):
        working = {"A": member(), "B": member(phase="3-development", status="in-progress",
                                              review=False)}
        problems = self.check(working, {"A": working["A"]})
        self.assertEqual([c for c, _ in problems if "B" in _], ["C28"])
        self.assertTrue(any("3-development" in m for _, m in problems))

    def test_a_waiting_member_not_in_the_commit_is_unmerged(self):
        working = {"A": member(), "B": member()}
        problems = self.check(working, {"A": working["A"]})
        self.assertEqual(len(problems), 1)
        self.assertEqual(problems[0][0], "C28")
        self.assertIn("B is not in abc1234", problems[0][1])

    def test_a_member_whose_review_is_unsigned_in_the_commit_is_refused(self):
        working = {"A": member()}
        problems = self.check(working, {"A": member(review=False)})
        self.assertEqual(problems[0][0], "C28")
        self.assertIn("4-review", problems[0][1])

    def test_a_stray_build_in_the_commit_is_named(self):
        stray = member(phase="3-development", status="in-progress", version="none", review=False)
        working = {"A": member(), "S": stray}
        problems = self.check(working, {"A": working["A"], "S": stray})
        self.assertEqual([c for c, _ in problems], ["C29"])
        self.assertIn("S is in abc1234", problems[0][1])

    def test_a_stray_needs_a_reason_and_a_date(self):
        stray = member(phase="3-development", status="in-progress", version="none", review=False)
        working = {"A": member(), "S": stray}
        at = {"A": working["A"], "S": stray}
        table = "## Also in this commit\n\n| Build | Phase in the commit | Why it can go live | " \
                "Agreed |\n|---|---|---|---|\n%s\n"
        none = self.check(working, at, table % "")
        self.assertIn("no row", none[0][1])
        bare = self.check(working, at, table % "| S | 3-development |  | 2026-11-02 |")
        self.assertIn("no reason", bare[0][1])
        proposed = self.check(working, at,
                              table % "| S | 3-development | behind a flag | proposed |")
        self.assertIn("proposed", proposed[0][1])
        agreed = self.check(working, at,
                            table % "| S | 3-development | behind a flag | 2026-11-02 |")
        self.assertEqual(agreed, [])

    def test_finished_and_abandoned_builds_are_not_strays(self):
        done = member(phase="5-publish", status="signed-off")
        done["signed_off"] = ["1-requirements", "2-design", "3-development", "4-review",
                              "5-publish"]
        gone = member(phase="3-development", status="abandoned", version="none", review=False)
        working = {"A": member(), "D": done, "G": gone}
        self.assertEqual(self.check(working, dict(working)), [])

    def test_another_versions_build_in_the_commit_is_a_stray(self):
        other = member(version="2026-12-01")
        working = {"A": member(), "O": other}
        problems = self.check(working, dict(working))
        self.assertEqual([c for c, _ in problems], ["C29"])


class TestAcknowledgedRows(unittest.TestCase):
    def test_reads_the_also_in_this_commit_table(self):
        from pipeline_lib import versions
        text = ("## Members\n\nx\n\n## Also in this commit\n\n<!-- note -->\n\n"
                "| Build | Phase in the commit | Why it can go live | Agreed |\n|---|---|---|---|\n"
                "| S1 | 3-development | behind a flag | 2026-11-02 |\n\n## Rolling back\n")
        self.assertEqual(versions.acknowledged(text),
                         {"S1": ("behind a flag", "2026-11-02")})


class TestBuildsAt(Base):
    """builds_at against real git, after each way a branch reaches main (research R1)."""

    def state_file(self, name, signed):
        os.makedirs("docs/development/%s" % name, exist_ok=True)
        self.write("docs/development/%s/0-build.md" % name,
                   "---\nbuild: %s\nphase: 5-publish\nstatus: awaiting-version\n"
                   "signed_off: %s\nversion: 2026-11-02\n---\n" % (name, signed))

    def git(self, *argv):
        subprocess.run(["git"] + list(argv), check=True, capture_output=True)

    def merged_by(self, style):
        """Build B is developed on a branch and reaches main by merge, squash or rebase."""
        self.write("seed.txt", "seed\n")
        self.git("add", "-A")
        self.git("commit", "-qm", "base")
        self.git("checkout", "-qb", "feature")
        self.state_file("T261026.main.01.b", "1-requirements, 2-design, 3-development, 4-review")
        self.git("add", "-A")
        self.git("commit", "-qm", "B reviewed")
        self.git("checkout", "-q", "main")
        self.write("other.txt", "main moves on\n")
        self.git("add", "-A")
        self.git("commit", "-qm", "main moves on")
        if style == "merge":
            self.git("merge", "-q", "--no-ff", "feature", "-m", "merge B")
        elif style == "squash":
            self.git("merge", "-q", "--squash", "feature")
            self.git("commit", "-qm", "B squashed")
        else:
            self.git("checkout", "-q", "feature")
            self.git("rebase", "-q", "main")
            self.git("checkout", "-q", "main")
            self.git("merge", "-q", "--ff-only", "feature")
        self.git("branch", "-qD", "feature") if style != "merge" else None

    def found_after(self, style):
        from pipeline_lib import gitread
        self.merged_by(style)
        found = gitread.builds_at(".", "main")
        self.assertEqual(list(found), ["T261026.main.01.b"])
        self.assertIn("4-review", found["T261026.main.01.b"]["signed_off"])

    def test_found_after_a_merge_commit(self):
        self.found_after("merge")

    def test_found_after_a_squash_merge(self):
        self.found_after("squash")

    def test_found_after_a_rebase_merge(self):
        self.found_after("rebase")

    def test_a_build_not_yet_merged_is_not_in_the_commit(self):
        from pipeline_lib import gitread
        self.write("seed.txt", "seed\n")
        self.git("add", "-A")
        self.git("commit", "-qm", "base")
        self.git("checkout", "-qb", "feature")
        self.state_file("T261026.main.01.b", "1-requirements")
        self.git("add", "-A")
        self.git("commit", "-qm", "B")
        self.git("checkout", "-q", "main")
        self.assertEqual(gitread.builds_at(".", "main"), {})

    def test_a_repository_without_builds_reads_as_empty(self):
        from pipeline_lib import gitread
        self.write("seed.txt", "seed\n")
        self.git("add", "-A")
        self.git("commit", "-qm", "base")
        self.assertEqual(gitread.builds_at(".", "HEAD"), {})

    def test_show_and_ls_tree_are_read_only(self):
        from pipeline_lib import gitread
        self.assertIn("show", gitread.READ_ONLY)
        self.assertIn("ls-tree", gitread.READ_ONLY)


class TestVersionCommand(Base):
    """`pipeline version`: members, the version document and the precheck, in a scratch repo."""

    A = "T261026.main.01.alpha"
    B = "T261026.main.02.beta"
    S = "T261026.main.03.stray"
    V = "2026-11-02"
    DOC = "docs/development/versions/2026-11-02.md"

    def git(self, *argv):
        subprocess.run(["git"] + list(argv), check=True, capture_output=True)

    def state_file(self, name, phase, status, signed, version):
        os.makedirs("docs/development/%s" % name, exist_ok=True)
        self.write("docs/development/%s/0-build.md" % name,
                   "---\nbuild: %s\nphase: %s\nstatus: %s\nsigned_off: %s\nversion: %s\n"
                   "---\n" % (name, phase, status, signed, version))

    def squash_in(self, name, *state_args):
        self.git("checkout", "-qb", "work")
        self.state_file(name, *state_args)
        self.git("add", "-A")
        self.git("commit", "-qm", "work on %s" % name)
        self.git("checkout", "-q", "main")
        self.git("merge", "-q", "--squash", "work")
        self.git("commit", "-qm", "squashed %s" % name)
        self.git("branch", "-qD", "work")

    def scenario(self):
        """A squash-merged waiting member, an unmerged waiting member, a merged stray build."""
        os.makedirs("docs")
        self.write("docs/project.md", "| fact | value |\n|---|---|\n| main | main |\n"
                   "| merge | squash |\n")
        self.git("add", "-A")
        self.git("commit", "-qm", "base")
        reviewed = "1-requirements, 2-design, 3-development, 4-review"
        self.squash_in(self.A, "5-publish", "awaiting-version", reviewed, self.V)
        self.squash_in(self.S, "3-development", "in-progress", "1-requirements, 2-design", "none")
        self.state_file(self.B, "5-publish", "awaiting-version", reviewed, self.V)

    def test_it_needs_a_version(self):
        self.assertEqual(self.run_cmd("version")[0], 2)

    def test_a_version_nobody_names_is_refused(self):
        self.scenario()
        code, text = self.run_cmd("version", "9.9")
        self.assertEqual(code, 1)
        self.assertIn("no unfinished build records version: 9.9", text)

    def test_names_the_unmerged_member_and_the_stray_build(self):
        self.scenario()
        code, text = self.run_cmd("version", self.V)
        self.assertEqual(code, 1)
        self.assertIn("go-live commit:", text)
        self.assertIn("tip of main", text)
        self.assertIn("C28  %s is not in" % self.B, text)
        self.assertIn("C29  %s is in" % self.S, text)
        self.assertNotIn(self.A + " is not", text)

    def test_creates_the_document_and_lists_every_member(self):
        self.scenario()
        self.run_cmd("version", self.V)
        doc = self.read(self.DOC)
        self.assertIn("# Version %s" % self.V, doc)
        self.assertIn("[%s](../%s/0-build.md) — waiting" % (self.A, self.A), doc)
        self.assertIn("[%s](../%s/0-build.md) — waiting" % (self.B, self.B), doc)

    def test_a_clean_version_passes_once_the_stray_is_acknowledged(self):
        self.scenario()
        fm, body = state.read("docs/development/%s/0-build.md" % self.B)
        fm["version"] = "2026-12-01"  # the member that slipped leaves the version (S3)
        state.write("docs/development/%s/0-build.md" % self.B, fm, body)
        self.run_cmd("version", self.V)
        self.patch(self.DOC, "|---|---|---|---|\n",
                   "|---|---|---|---|\n| %s | 3-development | behind a flag | 2026-11-02 |\n"
                   % self.S)
        code, text = self.run_cmd("version", self.V)
        self.assertEqual(code, 0, text)
        self.assertIn("precheck clean", text)

    def test_rerunning_keeps_what_the_developer_wrote(self):
        self.scenario()
        self.run_cmd("version", self.V)
        self.patch(self.DOC, "## Release notes\n", "## Release notes\n\nUsers can do the thing.\n")
        self.run_cmd("version", self.V)
        self.assertIn("Users can do the thing.", self.read(self.DOC))

    def test_none_is_not_a_version(self):
        # none means "goes live alone"; gathering every such build would sweep in a teammate's
        self.scenario()
        code, text = self.run_cmd("version", "none")
        self.assertEqual(code, 1)
        self.assertIn("goes live alone", text)
        self.assertFalse(os.path.exists("docs/development/versions/none.md"))
        code, text = self.run_cmd("version", self.V, "--rename", "none")
        self.assertEqual(code, 1)
        self.assertIn("goes live alone", text)
        code, text = self.run_cmd("signoff", "--version", "none")
        self.assertEqual(code, 1)
        self.assertIn("goes live alone", text)

    def test_versions_folder_is_not_a_build(self):
        self.scenario()
        self.run_cmd("version", self.V)
        self.assertNotIn("versions", layout.builds(layout.repo_root()))


class WaitingBase(Base):
    V = "2026-11-02"
    SECOND = "%s.second" % ID2

    def deploys(self):
        self.patch("docs/project.md", "| delivery | — |", "| delivery | deploy |")
        self.patch("docs/project.md", "| publish | — |", "| publish | manual: go live by hand |")

    def waiting(self, version=None):
        self.through_review()
        self.deploys()
        self.publish_phase()
        self.set(STATE, version=version or self.V, status="awaiting-version")

    def set(self, path, **values):
        fm, body = state.read(path)
        fm.update(values)
        state.write(path, fm, body)

    def codes(self, build=BUILD):
        from pipeline_lib import cmd_check
        return [c for c, _ in cmd_check.validate(layout.repo_root(), build)]

    def tags_at_head(self):
        return subprocess.run(["git", "tag", "--points-at", "HEAD"], capture_output=True,
                              text=True, check=True).stdout.split()


class TestWaiting(WaitingBase):
    """A build reviewed and merged waits in publish for its version (M3), and is never finished."""

    def test_a_waiting_build_is_valid_in_publish(self):
        self.waiting()
        self.assertNotIn("C27", self.codes())
        self.assertNotIn("C1", self.codes())

    def test_c27_waiting_outside_publish(self):
        self.through_development()
        self.set(STATE, version=self.V, status="awaiting-version")
        self.assertIn("C27", self.codes())

    def test_c27_waiting_with_no_version(self):
        self.waiting(version="none")
        self.assertIn("C27", self.codes())

    def test_c27_is_bookkeeping_so_the_hook_blocks_on_it(self):
        from pipeline_lib import cmd_check
        self.through_development()
        self.set(STATE, version=self.V, status="awaiting-version")
        self.assertIn("C27", [c for _, c, _ in cmd_check.gate(layout.repo_root(), "t")])

    def test_the_gate_is_silent_on_a_waiting_build(self):
        from pipeline_lib import cmd_check
        self.waiting()
        self.patch(REVIEW, "| Pass | — |", "| Pass | Reachable on the live site |")
        self.assertIn("C25", self.codes())  # its live check is still to come
        self.assertEqual(cmd_check.gate(layout.repo_root(), "t"), [])

    def test_the_guess_passes_over_a_waiting_build(self):
        self.waiting()
        self.run_cmd("new", "second")
        self.assertEqual(layout.current_build(layout.repo_root()), self.SECOND)
        code, text = self.run_cmd("next", "carry on")
        self.assertEqual(code, 0, text)
        self.assertIn("next: carry on", self.read("docs/development/%s/0-build.md"
                                                  % self.SECOND))

    def test_a_lone_waiting_build_is_still_the_guess(self):
        self.waiting()
        self.assertEqual(layout.current_build(layout.repo_root()), BUILD)

    def test_two_waiting_builds_still_ask_which(self):
        self.waiting()
        self.run_cmd("new", "second")
        self.set("docs/development/%s/0-build.md" % self.SECOND, status="awaiting-version")
        with self.assertRaises(layout.LayoutError):
            layout.current_build(layout.repo_root())

    def test_a_waiting_build_is_not_signed_off_alone(self):
        self.waiting()
        self.commit()
        code, text = self.run_cmd("signoff", BUILD)
        self.assertEqual(code, 1)
        self.assertIn("pipeline signoff --version %s" % self.V, text)
        self.assertNotIn("build/", subprocess.run(["git", "tag"], capture_output=True,
                                                  text=True).stdout)

    def test_a_shared_version_is_not_signed_off_by_one_member(self):
        self.waiting()
        self.set(STATE, status="in-progress")
        self.run_cmd("new", "second")
        self.set("docs/development/%s/0-build.md" % self.SECOND, version=self.V)
        self.commit()
        code, text = self.run_cmd("signoff", BUILD)
        self.assertEqual(code, 1)
        self.assertIn(self.SECOND, text)
        self.assertIn("--version", text)

    def test_status_shows_what_holds_a_version(self):
        self.waiting()
        self.run_cmd("new", "second")
        self.set("docs/development/%s/0-build.md" % self.SECOND, version=self.V)
        text = self.run_cmd("status")[1]
        self.assertIn("version %s: 1 of 2 waiting" % self.V, text)
        self.assertIn("%s in 1-requirements (in-progress)" % self.SECOND, text)

    def test_a_waiting_build_is_not_finished_for_candidates(self):
        self.waiting()
        self.assertIn("no finished build", self.run_cmd("candidates")[1])


class TestJointSignoff(WaitingBase):
    """One sign-off puts a whole version to bed: every member complete, every tag on one commit."""

    DOC = "docs/development/versions/2026-11-02.md"
    SECOND_STATE = "docs/development/%s.second/0-build.md" % ID2

    def two_members(self, delivered=True):
        self.waiting()
        self.run_cmd("new", "second", "--small")
        self.set(self.SECOND_STATE, phase="5-publish", status="awaiting-version", version=self.V,
                 signed_off=["1-requirements", "2-design", "3-development", "4-review"])
        self.commit()
        self.run_cmd("version", self.V)
        if delivered:
            self.patch(self.DOC, "## What was delivered\n",
                       "## What was delivered\n\nThe commit went live on the live server.\n")
        self.patch(self.DOC, "## Edit log\n", "## Edit log\n\n- **2026-11-02** — went live\n")
        self.commit()

    def test_one_signoff_completes_every_member(self):
        self.two_members()
        code, text = self.run_cmd("signoff", "--version", self.V)
        self.assertEqual(code, 0, text)
        for path in (STATE, self.SECOND_STATE):
            fm = state.read(path)[0]
            self.assertIn("5-publish", fm["signed_off"])
            self.assertEqual(fm["status"], "signed-off")
            self.assertEqual(fm["next"], "build complete")
        self.assertEqual(sorted(self.tags_at_head()),
                         sorted(["build/" + BUILD, "build/" + self.SECOND, "v" + self.V]))
        self.assertIn("git push", text)
        self.assertIn("tagged v%s\n" % self.V, text)  # a deployed version has no stage

    def test_refused_while_a_member_owes_a_live_check(self):
        self.two_members()
        self.patch(REVIEW, "| Pass | — |", "| Pass | Reachable on the live site |")
        self.commit()
        code, text = self.run_cmd("signoff", "--version", self.V)
        self.assertEqual(code, 1)
        self.assertIn("C25", text)
        self.assertEqual(self.tags_at_head(), [])

    def test_refused_on_a_dirty_tree(self):
        self.two_members()
        self.write("stray.txt", "uncommitted\n")
        code, text = self.run_cmd("signoff", "--version", self.V)
        self.assertEqual(code, 1)
        self.assertIn("not clean", text)
        self.assertNotIn("5-publish", state.read(STATE)[0]["signed_off"])

    def test_c30_needs_what_was_delivered(self):
        self.two_members(delivered=False)
        code, text = self.run_cmd("signoff", "--version", self.V)
        self.assertEqual(code, 1)
        self.assertIn("C30", text)

    def test_refused_while_a_stray_is_unacknowledged(self):
        self.two_members()
        self.run_cmd("new", "third")
        self.commit()
        code, text = self.run_cmd("signoff", "--version", self.V)
        self.assertEqual(code, 1)
        self.assertIn("C29", text)

    def test_refused_while_a_member_is_not_waiting(self):
        self.two_members()
        self.set(self.SECOND_STATE, status="in-progress")
        self.commit()
        code, text = self.run_cmd("signoff", "--version", self.V)
        self.assertEqual(code, 1)
        self.assertIn("C28", text)

    def test_a_version_nobody_names_is_refused(self):
        self.two_members()
        code, text = self.run_cmd("signoff", "--version", "9.9")
        self.assertEqual(code, 1)
        self.assertIn("no unfinished build records version: 9.9", text)

    def test_a_published_version_is_never_joined(self):
        self.two_members()
        self.run_cmd("signoff", "--version", self.V)
        fm = state.read(STATE)[0]
        self.set(STATE, status="in-progress", signed_off=fm["signed_off"][:-1])
        self.assertIn("C21", self.codes())


class TestLoneGoLive(WaitingBase):
    """A build going live alone is prechecked too (M7, M8 as amended): merged, and no stray."""

    def lone(self):
        self.through_review()
        self.deploys()
        self.patch("docs/project.md", "| main | — |", "| main | main |")
        self.publish_phase()

    def test_merged_and_alone_signs_off(self):
        self.lone()
        self.commit()
        code, text = self.run_cmd("signoff")
        self.assertEqual(code, 0, text)

    def test_unmerged_is_refused(self):
        self.through_review()  # the review sign-off is not yet committed, so main lacks it
        self.subprocess_git("checkout", "-qb", "feature")
        self.deploys()
        self.patch("docs/project.md", "| main | — |", "| main | main |")
        self.publish_phase()
        self.commit()
        code, text = self.run_cmd("signoff")
        self.assertEqual(code, 1)
        self.assertIn("C28", text)
        self.assertNotIn("build/", " ".join(self.tags_at_head()))

    THIRD_ROW = "| %s.third | 1-requirements | documents only | 2026-11-02 |\n" % ID2

    def acknowledge_third(self):
        self.patch(PUBLISH, "|---|---|---|---|\n\n## Rolling back",
                   "|---|---|---|---|\n%s\n## Rolling back" % self.THIRD_ROW)

    def test_a_stray_is_refused_until_acknowledged(self):
        self.lone()
        self.run_cmd("new", "third")
        self.commit()
        code, text = self.run_cmd("signoff", BUILD)
        self.assertEqual(code, 1)
        self.assertIn("C29", text)
        self.acknowledge_third()
        self.commit()
        code, text = self.run_cmd("signoff", BUILD)
        self.assertEqual(code, 0, text)

    def test_check_names_a_stray_before_the_go_live(self):
        # the sign-off comes after the go-live, so check is where the developer hears of it first
        self.lone()
        self.run_cmd("new", "third", "--small")  # small, so check has nothing else to say of it
        self.commit()
        code, text = self.run_cmd("check")
        self.assertEqual(code, 1)
        self.assertIn("C29", text)
        self.acknowledge_third()
        code, text = self.run_cmd("check")
        self.assertEqual(code, 0, text)

    def test_check_leaves_a_waiting_member_to_its_version(self):
        self.waiting()
        self.patch("docs/project.md", "| main | — |", "| main | main |")
        self.run_cmd("new", "third")
        self.commit()
        _, text = self.run_cmd("check")
        self.assertNotIn("C29", text)

    def test_a_small_build_acknowledges_in_its_state_file(self):
        tiny = "docs/development/%s.tiny/0-build.md" % ID
        self.run_cmd("new", "tiny", "--small")
        self.deploys()
        self.patch("docs/project.md", "| main | — |", "| main | main |")
        self.patch("docs/project.md", "| test | — |", "| test | python3 |")
        self.set(tiny, phase="5-publish", status="in-progress",
                 signed_off=["1-requirements", "2-design", "3-development", "4-review"])
        self.run_cmd("new", "third")
        self.commit()
        code, text = self.run_cmd("signoff", ID + ".tiny")
        self.assertEqual(code, 1)
        self.assertIn("C29", text)
        self.write(tiny, self.read(tiny) + "\n## Also in this commit\n\n| Build | Phase in the commit "
                   "| Why it can go live | Agreed |\n|---|---|---|---|\n" + self.THIRD_ROW)
        self.commit()
        code, text = self.run_cmd("signoff", ID + ".tiny")
        self.assertEqual(code, 0, text)

    def test_a_build_that_distributes_is_not_prechecked(self):
        self.through_review()
        self.patch("docs/project.md", "| publish | — |", "| publish | python3 |")
        self.publish_phase()
        self.plan_version("0.1.0-alpha", "alpha")
        self.run_cmd("new", "third")
        self.commit()
        code, text = self.run_cmd("signoff", BUILD)
        self.assertEqual(code, 0, text)

    def subprocess_git(self, *argv):
        subprocess.run(["git"] + list(argv), check=True, capture_output=True)


class TestFormatMovesPublishAcross(WaitingBase):
    """S5: a build already in publish, written before the go-live checks, gains their table."""

    def in_publish(self, deploy=True):
        self.through_review()
        if deploy:
            self.deploys()
        else:
            self.patch("docs/project.md", "| publish | — |", "| publish | python3 |")
        self.publish_phase()
        start = self.read(PUBLISH).index("## Also in this commit")
        end = self.read(PUBLISH).index("## Rolling back")
        self.write(PUBLISH, self.read(PUBLISH)[:start] + self.read(PUBLISH)[end:])

    def test_a_deploying_build_in_publish_gains_the_table(self):
        self.in_publish()
        code, text = self.run_cmd("format")
        self.assertIn("added ## Also in this commit", text)
        doc = self.read(PUBLISH)
        self.assertIn("## Also in this commit\n\n| Build | Phase in the commit | Why it can go live "
                      "| Agreed |\n|---|---|---|---|\n", doc)
        self.assertLess(doc.index("## Also in this commit"), doc.index("## Rolling back"))
        self.assertEqual(self.run_cmd("format")[1].strip(), "already in the current layout")

    def test_a_distributing_build_is_left_alone(self):
        self.in_publish(deploy=False)
        self.run_cmd("format")
        self.assertNotIn("Also in this commit", self.read(PUBLISH))

    def test_a_finished_build_is_left_alone(self):
        self.in_publish()
        self.commit()
        self.run_cmd("signoff")
        self.run_cmd("format")
        self.assertNotIn("Also in this commit", self.read(PUBLISH))


class TestVersionsByValue(WaitingBase):
    """S1, S3: VERSIONS.md groups by the version builds name, not by where they sit."""

    ID3 = "T%s.main.03" % TODAY

    def three(self, first, second, third):
        for slug, version in zip(("one", "two", "three"), (first, second, third)):
            self.run_cmd("new", slug, "--small")
        self.set("docs/development/%s.one/0-build.md" % ID, version=first)
        self.set("docs/development/%s.two/0-build.md" % ID2, version=second)
        self.set("docs/development/%s.three/0-build.md" % self.ID3, version=third)
        self.run_cmd("index")
        return self.read(VERSIONS)

    def link(self, ident, slug):
        return "[%s](%s.%s/0-build.md)" % (ident, ident, slug)

    def test_members_share_one_row_wherever_they_sit(self):
        text = self.three("2026-11-02", "2026-12-01", "2026-11-02")
        self.assertIn("| 2026-11-02 | — | %s, %s | — | planned | — |"
                      % (self.link(ID, "one"), self.link(self.ID3, "three")), text)
        self.assertIn("| 2026-12-01 | — | %s | — | planned | — |" % self.link(ID2, "two"), text)

    def test_a_build_with_no_version_rides_with_the_next(self):
        text = self.three("none", "2026-11-02", "none")
        self.assertIn("| 2026-11-02 | — | %s, %s | — | planned | — |"
                      % (self.link(ID, "one"), self.link(ID2, "two")), text)
        self.assertIn("| — | — | %s | — | not in a version yet | — |"
                      % self.link(self.ID3, "three"), text)

    def test_a_version_whose_members_all_wait_is_waiting(self):
        self.three("2026-11-02", "2026-11-02", "none")
        for ident, slug in ((ID, "one"), (ID2, "two")):
            self.set("docs/development/%s.%s/0-build.md" % (ident, slug), phase="5-publish",
                     status="awaiting-version")
        self.run_cmd("index")
        self.assertIn("| 2026-11-02 | — | %s, %s | — | waiting | — |"
                      % (self.link(ID, "one"), self.link(ID2, "two")), self.read(VERSIONS))

    def test_a_member_that_slips_moves_to_its_new_version(self):
        self.three("2026-11-02", "2026-12-01", "2026-11-02")
        self.set("docs/development/%s.three/0-build.md" % self.ID3, version="2026-12-01")
        self.run_cmd("index")
        text = self.read(VERSIONS)
        self.assertIn("| 2026-11-02 | — | %s | — | planned | — |" % self.link(ID, "one"), text)
        self.assertIn("| 2026-12-01 | — | %s, %s | — | planned | — |"
                      % (self.link(ID2, "two"), self.link(self.ID3, "three")), text)


class TestDistributedVersion(TestJointSignoff):
    """S4: the same flow for a project that distributes, where a version also has a stage."""

    def deploys(self):
        self.patch("docs/project.md", "| publish | — |", "| publish | python3 |")

    def two_members(self, delivered=True):
        TestJointSignoff.two_members(self, delivered=False)
        for path in (STATE, self.SECOND_STATE):
            self.set(path, stage="alpha")
        if delivered:
            self.patch(self.DOC, "## What was delivered\n",
                       "## What was delivered\n\nThe package, with its checksum.\n")
        self.commit()

    def test_one_signoff_completes_every_member(self):
        self.two_members()
        code, text = self.run_cmd("signoff", "--version", self.V)
        self.assertEqual(code, 0, text)
        self.assertIn("tagged v%s (alpha)" % self.V, text)
        self.assertEqual(sorted(self.tags_at_head()),
                         sorted(["build/" + BUILD, "build/" + self.SECOND, "v" + self.V]))

    def test_members_on_different_stages_are_refused(self):
        self.two_members()
        self.set(self.SECOND_STATE, stage="beta")
        self.commit()
        code, text = self.run_cmd("signoff", "--version", self.V)
        self.assertEqual(code, 1)
        self.assertIn("C28", text)
        self.assertIn("stage", text)


class TestRenameVersion(WaitingBase):
    """S6: a version carries a working name until its go-live date is known."""

    DOC = TestJointSignoff.DOC
    SECOND_STATE = TestJointSignoff.SECOND_STATE
    two_members = TestJointSignoff.two_members
    NEW = "2026-11-04"
    NEW_DOC = "docs/development/versions/2026-11-04.md"

    def renamed(self):
        self.two_members()
        self.patch(PUBLISH, "| Builds included |  |",
                   "| Builds included | [version](../versions/%s.md) |" % self.V)
        self.commit()
        return self.run_cmd("version", self.V, "--rename", self.NEW)

    def test_every_member_the_document_and_its_links_follow(self):
        code, text = self.renamed()
        self.assertEqual(code, 0, text)
        for path in (STATE, self.SECOND_STATE):
            self.assertEqual(state.read(path)[0]["version"], self.NEW)
        self.assertFalse(os.path.exists(self.DOC))
        doc = self.read(self.NEW_DOC)
        self.assertIn("# Version %s\n" % self.NEW, doc)
        self.assertIn("The commit went live", doc, "the document's text moves with it")
        self.assertIn("../versions/%s.md" % self.NEW, self.read(PUBLISH))
        self.assertIn("renamed version %s -> %s" % (self.V, self.NEW), text)
        self.assertEqual(self.run_cmd("check")[0], 0, self.run_cmd("check")[1])

    def test_the_renamed_version_signs_off_under_its_new_name(self):
        self.renamed()
        self.commit()
        code, text = self.run_cmd("signoff", "--version", self.NEW)
        self.assertEqual(code, 0, text)
        self.assertIn("v" + self.NEW, self.tags_at_head())

    def test_a_name_another_build_uses_is_refused(self):
        self.two_members()
        self.set(self.SECOND_STATE, version=self.NEW)
        self.commit()
        code, text = self.run_cmd("version", self.V, "--rename", self.NEW)
        self.assertEqual(code, 1)
        self.assertIn("already names version %s" % self.NEW, text)
        self.assertEqual(state.read(STATE)[0]["version"], self.V)

    def test_a_tagged_name_is_refused(self):
        self.two_members()
        subprocess.run(["git", "tag", "v" + self.NEW], check=True)
        code, text = self.run_cmd("version", self.V, "--rename", self.NEW)
        self.assertEqual(code, 1)
        self.assertIn("already tagged", text)

    def test_a_name_with_a_document_already_is_refused(self):
        self.two_members()
        self.write(self.NEW_DOC, "# Version 2026-11-04\n")
        code, text = self.run_cmd("version", self.V, "--rename", self.NEW)
        self.assertEqual(code, 1)
        self.assertIn("already exists", text)

    def test_a_name_a_tag_cannot_hold_is_refused(self):
        self.two_members()
        self.assertEqual(self.run_cmd("version", self.V, "--rename", "next week")[0], 1)
        self.assertEqual(self.run_cmd("version", self.V, "--rename", "a/b")[0], 1)


class TestWorkingNameGuard(WaitingBase):
    """S6: a deployed version is tagged by its go-live date, so a forgotten rename is refused."""

    DOC = "docs/development/versions/teacher-dashboard.md"
    SECOND_STATE = TestJointSignoff.SECOND_STATE

    def working(self):
        self.V = "teacher-dashboard"
        TestJointSignoff.two_members(self)

    def test_signing_off_a_working_name_is_refused(self):
        self.working()
        code, text = self.run_cmd("signoff", "--version", "teacher-dashboard")
        self.assertEqual(code, 1)
        self.assertIn("C31", text)
        self.assertIn("pipeline version teacher-dashboard --rename <YYYY-MM-DD>", text)
        self.assertEqual(self.tags_at_head(), [])

    def test_keep_name_signs_it_off_as_it_is(self):
        self.working()
        code, text = self.run_cmd("signoff", "--version", "teacher-dashboard", "--keep-name")
        self.assertEqual(code, 0, text)
        self.assertIn("vteacher-dashboard", self.tags_at_head())

    def test_a_second_go_live_the_same_day_is_a_date(self):
        from pipeline_lib import versions
        for name in ("2026-10-29", "2026-10-29.2"):
            self.assertTrue(versions.is_dated(name), name)
        for name in ("teacher-dashboard", "2026-10", "29-10-2026", "0.1.0-alpha"):
            self.assertFalse(versions.is_dated(name), name)

    def test_a_lone_member_signing_off_alone_is_guarded_too(self):
        self.through_review()
        self.deploys()
        self.publish_phase()
        self.set(STATE, version="teacher-dashboard")
        self.commit()
        code, text = self.run_cmd("signoff")
        self.assertEqual(code, 1)
        self.assertIn("C31", text)


if __name__ == "__main__":
    unittest.main()
