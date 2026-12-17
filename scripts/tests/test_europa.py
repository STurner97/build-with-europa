"""Tests for the dispatcher. Run: python3 -m unittest discover -s scripts/tests

Each test builds a throwaway git repo, so nothing here touches a real project.
"""

import datetime
import io
import os
import re
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from europa_lib import build_id, cli, layout, state  # noqa: E402
import flat_builds  # noqa: E402

# Base.setUp makes the user "t" on branch main, so the first build of the day is T<YYMMDD>.main.01
TODAY = datetime.date.today().strftime("%y%m%d")
ID = "T%s.main.01" % TODAY
ID2 = "T%s.main.02" % TODAY
BUILD = ID + ".thing"
ISO_TODAY = datetime.date.today().isoformat()
# A build made of iterations, as new makes it on branch main
NESTED = "%s.main.thing" % ISO_TODAY
NESTED_DIR = "docs/development/%s" % NESTED
NESTED_STATE = NESTED_DIR + "/0-build.md"
REQS = "docs/development/%s/1-requirements.md" % BUILD
DESIGN = "docs/development/%s/2-design.md" % BUILD
DEV = "docs/development/%s/3-code.md" % BUILD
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

    def new_flat(self, *argv):
        """An old flat build, as new made them before builds had iterations. Most of these tests
        keep flat builds working; new builds with iterations are tested in TestIterations."""
        out, err = io.StringIO(), io.StringIO()
        try:
            code = flat_builds.create_flat(list(argv), cli.Out(out, err))
        except layout.LayoutError as exc:
            err.write(str(exc))
            code = 1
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
        self.new_flat("thing", *extra)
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
        self.run_cmd("phase", "3-code")
        self.accept()
        self.log(DEV)
        self.commit()
        return self.run_cmd("signoff")

    def review(self, acceptance=True, next_steps=True, verdict="Pass", met="Pass", owed="—"):
        self.run_cmd("phase", "4-review")
        header = ("| # | Requirement | After code | Now | Owed to publish |\n"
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
        self.new_flat("first")
        self.new_flat("second")
        root = layout.repo_root()
        self.assertEqual(layout.builds(root), [ID + ".first", ID2 + ".second"])

    def test_same_slug_gets_its_own_id(self):
        self.new_flat("thing")
        code, _ = self.new_flat("thing")
        self.assertEqual(code, 0)
        self.assertEqual(layout.builds(layout.repo_root()), [BUILD, ID2 + ".thing"])

    def test_refuses_bad_slug(self):
        code, text = self.new_flat("Not A Slug")
        self.assertEqual(code, 1)
        self.assertIn("lowercase", text)

    def test_scaffolds_brief_and_index(self):
        self.new_flat("thing")
        self.assertTrue(os.path.exists("docs/project.md"))
        self.assertTrue(os.path.exists("docs/development/README.md"))

    def test_records_the_current_format(self):
        from europa_lib import model
        self.new_flat("thing")
        fm, _ = state.read(STATE)
        self.assertEqual(fm["format"], str(model.FORMAT))

    def test_is_idempotent(self):
        self.new_flat("thing")
        before = self.read(STATE)
        self.new_flat("thing")
        self.assertEqual(before, self.read(STATE))


class TestPhase(Base):
    def test_refuses_unsigned_predecessor(self):
        self.start()
        code, text = self.run_cmd("phase", "2-design")
        self.assertEqual(code, 1)
        self.assertIn("not signed off", text)

    def test_refuses_to_skip_a_phase(self):
        self.through_requirements()
        code, text = self.run_cmd("phase", "3-code")
        self.assertEqual(code, 1)
        self.assertIn("2-design", text)

    def test_force_records_the_shortcut(self):
        self.through_requirements()
        self.run_cmd("phase", "3-code", "--force")
        fm, _ = state.read(STATE)
        self.assertIn("3-code", fm["forced"])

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
        from europa_lib import model
        self.assertNotIn("beta", model.OPTIONAL_KEYS)
        self.assertIn("accepted", model.OPTIONAL_KEYS)

    def test_going_back_needs_reopen(self):
        self.through_development()
        self.run_cmd("phase", "4-review")
        code, text = self.run_cmd("phase", "3-code")
        self.assertEqual(code, 1)
        self.assertIn("--reopen", text)

    def test_reopen_unsigns_that_phase_and_later_and_clears_accepted(self):
        self.through_development()
        self.run_cmd("phase", "4-review")
        code, text = self.run_cmd("phase", "3-code", "--reopen")
        self.assertEqual(code, 0, text)
        fm, _ = state.read(STATE)
        self.assertEqual(fm["phase"], "3-code")
        self.assertEqual(fm["signed_off"], ["1-requirements", "2-design"])
        self.assertNotIn("accepted", fm)
        self.assertIn("3-code", fm["reopened"])

    def test_reaccepting_after_reopen_records_the_new_commit(self):
        self.through_development()
        first = self.head()
        self.run_cmd("phase", "4-review")
        self.run_cmd("phase", "3-code", "--reopen")
        self.write("fix.txt", "a fix")
        self.commit()
        code, text = self.run_cmd("signoff")
        self.assertEqual(code, 0, text)
        fm, _ = state.read(STATE)
        self.assertNotEqual(fm["accepted"], first)
        self.assertEqual(fm["accepted"], self.head())

    def test_retired_phase_name_points_at_its_replacement(self):
        self.through_design()
        for old, new in (("3-implementation", "3-code"), ("4-testing", "3-code"),
                         ("5-review", "4-review")):
            code, text = self.run_cmd("phase", old)
            self.assertEqual(code, 1, old)
            self.assertIn(new, text)

    def test_small_build_gets_no_phase_document(self):
        self.new_flat("thing", "--small")
        self.run_cmd("phase", "1-requirements")
        self.assertFalse(os.path.exists(REQS))

    def test_exactly_one_nav_region_after_repeated_index(self):
        self.through_requirements()
        for _ in range(3):
            self.run_cmd("index")
        self.assertEqual(self.read(REQS).count("<!-- europa:nav -->"), 1)

    def test_legacy_fences_are_renamed_not_duplicated(self):
        self.through_requirements()
        self.patch(REQS, "europa:nav", "gravity:nav")
        self.patch("docs/development/README.md", "europa:index", "gravity:index")
        self.run_cmd("index")
        text = self.read(REQS)
        self.assertEqual(text.count("<!-- europa:nav -->"), 1)
        self.assertNotIn("gravity:", text)
        index = self.read("docs/development/README.md")
        self.assertEqual(index.count("<!-- europa:index -->"), 1)
        self.assertNotIn("gravity:", index)

    def test_pipeline_fences_are_kept_as_written(self):
        # documents from before the rename to europa keep their fences: index updates the
        # region but never renames the markers, and never adds a second region
        self.through_requirements()
        self.patch(REQS, "europa:nav", "pipeline:nav")
        self.patch("docs/development/README.md", "europa:index", "pipeline:index")
        for _ in range(2):
            self.run_cmd("index")
        text = self.read(REQS)
        self.assertEqual(text.count("<!-- pipeline:nav -->"), 1)
        self.assertEqual(text.count("<!-- /pipeline:nav -->"), 1)
        self.assertNotIn("europa:", text)
        index = self.read("docs/development/README.md")
        self.assertEqual(index.count("<!-- pipeline:index -->"), 1)
        self.assertNotIn("europa:", index)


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
        self.run_cmd("phase", "3-code")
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
        from europa_lib import cmd_check, layout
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
        self.commit()
        code, text = self.run_cmd("signoff")
        self.assertEqual(code, 0, text)
        self.assertIn("git push origin build/" + BUILD + "\n", text)
        self.assertIn("not releases", text)

    def test_is_idempotent(self):
        self.through_requirements()
        before = self.read(STATE)
        self.run_cmd("signoff")
        self.assertEqual(before, self.read(STATE))

    def test_development_signoff_refuses_a_dirty_tree_and_records_nothing(self):
        self.through_design()
        self.run_cmd("phase", "3-code")
        self.accept()
        self.log(DEV)
        before = self.read(STATE)
        code, text = self.run_cmd("signoff")
        self.assertEqual(code, 1)
        self.assertIn("not clean", text)
        self.assertIn("to commit:", text)  # the refusal carries `europa git`'s list
        self.assertEqual(before, self.read(STATE), "a refused signoff must change nothing")

    def test_development_signoff_records_the_accepted_commit(self):
        self.through_design()
        self.run_cmd("phase", "3-code")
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
        self.run_cmd("phase", "3-code")
        self.commit()
        code, text = self.run_cmd("signoff")
        self.assertEqual(code, 1)
        self.assertIn("C17", text)

    def test_a_pending_verdict_is_not_acceptance(self):
        self.through_design()
        self.run_cmd("phase", "3-code")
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
        from europa_lib import docs, model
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

    def test_an_old_builds_version_is_read_and_ignored(self):
        """Versions are gone: an old build that recorded one publishes without a v tag, and
        no check asks for a version or a stage."""
        self.through_review()
        self.patch("docs/project.md", "| publish | — |", "| publish | python3 |")
        self.publish_phase()
        fm, body = state.read(STATE)
        fm["version"] = "0.1.0-alpha.1"
        fm["stage"] = "gamma"
        state.write(STATE, fm, body)
        self.commit()
        code, text = self.run_cmd("signoff")
        self.assertEqual(code, 0, text)
        tags = subprocess.run(["git", "tag", "--list"], capture_output=True, text=True).stdout
        self.assertEqual(tags.split(), ["build/" + BUILD])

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

class TestVersions(Base):
    """Versions are gone. Old builds' version: lines are read and ignored."""

    def test_design_plans_no_version(self):
        self.through_requirements()
        self.run_cmd("phase", "2-design")
        self.assertNotIn("version", self.run_cmd("check")[1])

    def test_index_writes_no_versions_file(self):
        self.through_review()
        self.patch("docs/project.md", "| publish | — |", "| publish | python3 |")
        self.plan_version("0.1.0-alpha", "alpha")
        text = self.run_cmd("index")[1]
        self.assertFalse(os.path.exists(VERSIONS))
        self.assertNotIn("VERSIONS", text)

    def test_an_existing_versions_file_is_left_alone(self):
        self.through_design()
        os.makedirs("docs/development", exist_ok=True)
        self.write(VERSIONS, "# Versions\n\nOurs.\n")
        self.run_cmd("index")
        self.assertEqual(self.read(VERSIONS), "# Versions\n\nOurs.\n")

    def test_a_build_of_iterations_has_no_version(self):
        self.run_cmd("new", "thing")
        self.patch(NESTED_STATE, "format: 3\n", "format: 3\nversion: 1.0.0\n")
        self.assertIn("C1  0-build.md has version:, but versions are gone", self.run_cmd("check")[1])

    def test_the_templates_say_nothing_of_versions(self):
        """The templates builds of iterations are made from say nothing of versions."""
        from europa_lib import docs
        for name in ("build/0-build.md", "build/1-scope.md", "build/5-publish.md",
                     "iteration/0-iteration.md", "iteration/2-design.md", "iteration/3-code.md",
                     "iteration/4-review.md"):
            text = docs.template(name, {})
            self.assertNotRegex(text, r"(?i)\bversion|VERSIONS\.md|\bstage:", name)


class TestFormat(Base):
    def old_build(self):
        """A format 1 build, as an earlier version of the templates wrote it."""
        self.through_design()
        self.patch(DESIGN, "### Feature plan", "### Slice plan")
        self.patch(DESIGN, "### What this build retires\n", "### Retired heading\n")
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
        self.assertIn("### What this build retires\n\n_Not recorded: added by europa format._",
                      design)
        self.assertIn("We keep it in one file.", design)
        self.assertIn("### Retired heading", design, "an unknown section is kept")
        self.assertLess(design.index("### Manual checks"), design.index("### What this build retires"))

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
        from europa_lib import model
        self.old_build()
        self.run_cmd("format")
        self.assertNotIn("format", state.read(STATE)[0])
        self.assertIn("europa format " + BUILD + " --upgrade", self.run_cmd("status")[1])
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
        code, text = self.run_cmd("phase", "3-code")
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
        from europa_lib import cmd_check, layout
        problems = cmd_check.validate(layout.repo_root(), BUILD)
        self.assertTrue(problems, "an unfilled requirements document should fail check")
        self.assertEqual(cmd_check.bookkeeping_only(problems), [],
                         "nothing about an unfilled document is bookkeeping drift")

    def test_real_drift_is_always_blocking(self):
        self.start()
        self.patch(STATE, "build: " + BUILD, "build: 09-wrong")
        from europa_lib import cmd_check, layout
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

class TestBrownfield(Base):
    def test_existing_development_readme_prose_survives(self):
        os.makedirs("docs/development", exist_ok=True)
        self.write("docs/development/README.md", "# Development\n\nTeam notes that must survive.\n")
        self.new_flat("thing")
        text = self.read("docs/development/README.md")
        self.assertIn("Team notes that must survive.", text)
        self.assertIn(BUILD, text)

    def test_existing_brief_is_not_overwritten(self):
        os.makedirs("docs", exist_ok=True)
        self.write("docs/project.md", "# Mine\n\n| Fact | Value |\n|---|---|\n| test | make test |\n")
        self.new_flat("thing")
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
        self.assertEqual(flat_builds.initials(".")[0], "ST")
        subprocess.run(["git", "config", "europa.initials", "stu"], check=True)
        self.new_flat("thing")
        self.assertEqual(layout.builds(layout.repo_root()), ["STU%s.main.01.thing" % TODAY])

    def test_initials_still_read_from_the_old_pipeline_setting(self):
        subprocess.run(["git", "config", "user.name", "Scott Turner"], check=True)
        subprocess.run(["git", "config", "pipeline.initials", "stu"], check=True)
        self.assertEqual(flat_builds.initials("."), ("STU", "git config pipeline.initials"))
        subprocess.run(["git", "config", "europa.initials", "sct"], check=True)
        self.assertEqual(flat_builds.initials(".")[0], "SCT")

    def test_the_branch_is_part_of_the_id(self):
        subprocess.run(["git", "checkout", "-q", "-b", "feature/Login_Page"], check=True)
        self.new_flat("thing")
        self.assertEqual(layout.builds(layout.repo_root()),
                         ["T%s.feature-login-page.01.thing" % TODAY])

    def test_detached_head_is_refused(self):
        self.new_flat("thing")
        self.commit()
        subprocess.run(["git", "checkout", "-q", "--detach"], check=True)
        code, text = self.new_flat("other")
        self.assertEqual(code, 1)
        self.assertIn("detached", text)

    def test_id_previews_without_creating_anything(self):
        code, text = self.run_cmd("id")
        self.assertEqual(code, 0)
        self.assertIn("%s.main.<slug>" % ISO_TODAY, text)
        self.assertEqual(layout.builds(layout.repo_root()), [])
        self.assertIn("branch    main", self.run_cmd("id", "--parse", BUILD)[1])
        self.assertIn("slug      thing", self.run_cmd("id", "--parse", NESTED)[1])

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
        self.new_flat("theirs")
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
        from europa_lib import cmd_check
        self.start()
        self.run_cmd("phase", "1-requirements")
        self.as_user("Lewis Jones")
        self.new_flat("theirs")
        root = layout.repo_root()
        theirs = [b for b in layout.builds(root) if b.endswith(".theirs")][0]
        self.patch(layout.state_path(root, theirs), "build: " + theirs, "build: 09-wrong")
        self.assertEqual(cmd_check.gate(root, "t"), [])
        self.assertIn(theirs, [b for b, _, _ in cmd_check.gate(root, "Lewis Jones")])

    def test_the_gate_ignores_a_tool_missing_from_this_machine(self):
        from europa_lib import cmd_check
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
        self.run_cmd("phase", "3-code", "--reopen")
        self.commit()
        self.run_cmd("signoff")
        signers = [e for e in state.read(STATE)[0]["signed_off_by"]
                   if e.startswith("3-code=")]
        self.assertEqual(signers, ["3-code=t"])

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
    """`git` reads git and lists what is pending for the agent to group; it never commits."""

    HISTORY = ["Jupiter - Metis - New message category", "Merge branch 'develop' into Dev-Lewis",
               "Jupiter - StudentPortal - Update NEA Appeal form", "Add europa project doc",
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
        code, text = self.run_cmd("git")
        self.assertEqual(code, 0)
        self.assertIn("nothing to commit", text)

    def test_lists_the_files_and_never_groups_or_writes_a_message(self):
        self.history()
        self.write("Metis/Controllers/A.cs", "x\n")
        self.write("StudentPortal/Views/B.cshtml", "y\n")
        code, text = self.run_cmd("git")
        self.assertEqual(code, 0)
        self.assertIn("new            Metis/Controllers/A.cs", text)
        self.assertIn("new            StudentPortal/Views/B.cshtml", text)
        self.assertNotIn("git commit", text)
        self.assertNotIn("git add", text)
        self.assertNotIn("Jupiter - Metis", text, "the history is never copied")

    def test_best_practice_unless_the_brief_says_otherwise(self):
        self.history()
        self.write("Metis/A.cs", "x\n")
        self.assertIn("message form: best practice", self.run_cmd("git")[1])
        self.new_flat("thing")
        self.patch("docs/project.md", "| commits | — |", "| commits | `[<Area>] <what changed>` |")
        text = self.run_cmd("git")[1]
        self.assertIn("message form: [<Area>] <what changed>  (the brief's `commits` fact)", text)

    def test_staged_part_staged_and_renamed_are_told_apart(self):
        self.history()
        self.write("a.txt", "a\n")
        self.write("b.txt", "b\n")
        subprocess.run(["git", "add", "-A"], check=True)
        subprocess.run(["git", "commit", "-qm", "two"], check=True)
        self.write("a.txt", "a2\n")
        subprocess.run(["git", "add", "a.txt"], check=True)
        self.write("a.txt", "a3\n")
        subprocess.run(["git", "mv", "b.txt", "c.txt"], check=True)
        self.write("d.txt", "d\n")
        text = self.run_cmd("git")[1]
        self.assertIn("modified, part staged a.txt", text)
        self.assertIn("renamed, staged b.txt -> c.txt", text)
        self.assertIn("new            d.txt", text)
        self.assertIn("already staged", text)

    def test_secrets_output_large_and_binary_files_are_kept_out(self):
        self.history()
        self.write("Metis/Code.cs", "m\n")
        self.write("Metis/bin/Debug/x.txt", "bin\n")
        self.write(".env", "TOKEN=do-not-print\n")
        self.write("Metis/appsettings.Development.json", "{}\n")
        with open("logo.png", "wb") as fh:
            fh.write(b"\x89PNG\0\0")
        with open("dump.sql", "w") as fh:
            fh.write("x" * (2 * 1024 * 1024))
        text = self.run_cmd("git")[1]
        listed, kept = text.split("keep out of every commit")
        self.assertIn("Metis/Code.cs", listed)
        for path, why in ((".env", "may hold secrets"),
                          ("Metis/appsettings.Development.json", "may hold secrets"),
                          ("Metis/bin/Debug/x.txt", "run-time output: add `bin` to .gitignore"),
                          ("logo.png", "binary"), ("dump.sql", "large (2.0 MB)")):
            self.assertNotIn(path, listed)
            self.assertIn("%s    %s" % (path, why), kept)
        self.assertNotIn("do-not-print", text)

    def test_a_teammates_build_is_theirs_to_commit(self):
        self.history()
        self.new_flat("thing")
        subprocess.run(["git", "add", "-A"], check=True)
        subprocess.run(["git", "commit", "-qm", "build"], check=True)
        self.patch(STATE, "\n---\n", "\n---\n\nedited\n")
        self.assertNotIn("keep out", self.run_cmd("git")[1], "my own build is mine to commit")
        subprocess.run(["git", "config", "user.name", "Lewis Jones"], check=True)
        text = self.run_cmd("git")[1]
        kept = text.split("keep out of every commit")[1]
        self.assertIn("t's build: theirs to commit", kept)

    def test_suggesting_changes_nothing(self):
        self.history()
        self.write("Metis/A.cs", "x\n")
        self.write("seed.txt", "edited\n")
        before = self.git_state()
        self.run_cmd("git")
        self.assertEqual(self.git_state(), before)

    def test_git_is_only_read(self):
        from europa_lib import gitread
        for verb in ("commit", "add", "push", "tag", "reset", "checkout", "stash", "merge"):
            with self.assertRaises(gitread.NotReadOnly):
                gitread.read(".", verb)
        for name in ("cmd_git.py", "cmd_resolve.py"):
            with open(os.path.join(os.path.dirname(gitread.__file__), name),
                      encoding="utf-8") as fh:
                source = fh.read()
            self.assertNotIn("subprocess", source, "%s: every git call goes through gitread" % name)

    def test_the_old_name_still_runs(self):
        self.history()
        self.write("Metis/A.cs", "x\n")
        self.assertEqual(self.run_cmd("suggest")[1], self.run_cmd("git")[1])



OLD_DEV = "docs/development/%s/3-development.md" % BUILD


class TestCodePhase(Base):
    """3-development became 3-code. Builds written under the old name keep it, untouched."""

    def make_old(self):
        """Turn this build into one written before the rename: old document name, old state names."""
        if os.path.exists(DEV):
            os.rename(DEV, OLD_DEV)
        self.patch(STATE, "3-code", "3-development")
        for path in (REQS, DESIGN, OLD_DEV, "docs/development/README.md"):
            if os.path.exists(path):
                self.patch(path, "3-code.md", "3-development.md")
                self.patch(path, "Code →", "Development →")

    def test_entering_code_starts_at_write(self):
        self.through_design()
        self.run_cmd("phase", "3-code")
        self.assertIn("\nstep: write\n", self.read(STATE))
        self.assertIn("3-code/write", self.run_cmd("status")[1])

    def test_the_step_is_kept_while_in_code_and_dropped_after(self):
        self.through_design()
        self.run_cmd("phase", "3-code")
        self.patch(STATE, "step: write", "step: verify")
        self.run_cmd("phase", "3-code")
        self.assertIn("\nstep: verify\n", self.read(STATE))
        self.accept()
        self.log(DEV)
        self.commit()
        self.run_cmd("signoff")
        self.run_cmd("phase", "4-review")
        self.assertNotIn("step:", self.read(STATE))

    def test_reopening_code_starts_at_write_again(self):
        self.through_development()
        self.run_cmd("phase", "4-review")
        self.run_cmd("phase", "3-code", "--reopen")
        self.assertIn("\nstep: write\n", self.read(STATE))

    def test_the_step_is_never_checked(self):
        self.through_design()
        self.run_cmd("phase", "3-code")
        self.patch(STATE, "step: write", "step: anything")
        self.accept()
        self.log(DEV)
        code, text = self.run_cmd("check")
        self.assertEqual(code, 0, text)

    def test_the_old_name_is_accepted_and_means_code(self):
        self.through_design()
        code, text = self.run_cmd("phase", "3-development")
        self.assertEqual(code, 0, text)
        self.assertTrue(os.path.exists(DEV))
        self.assertFalse(os.path.exists(OLD_DEV))
        self.assertIn("\nphase: 3-code\n", self.read(STATE))

    def test_an_old_build_in_development_keeps_its_names_through_signoff(self):
        self.through_design()
        self.run_cmd("phase", "3-code")
        self.make_old()
        self.accept_in(OLD_DEV)
        self.log(OLD_DEV)
        self.commit()
        code, text = self.run_cmd("signoff")
        self.assertEqual(code, 0, text + self.run_cmd("check")[1])
        front = self.read(STATE).split("---")[1]
        self.assertIn("phase: 3-development", front)
        self.assertIn("signed_off: 1-requirements, 2-design, 3-development", front)
        self.assertNotIn("3-code", front)
        self.assertFalse(os.path.exists(DEV))
        self.assertIn(" 3-development/write ", self.run_cmd("status")[1])
        self.assertIn("| 3-development |", self.read("docs/development/README.md"))

    def test_an_old_build_moves_on_without_renaming_anything(self):
        self.through_development()
        self.make_old()
        self.commit()
        code, text = self.run_cmd("phase", "4-review")
        self.assertEqual(code, 0, text)
        before = self.read(OLD_DEV)
        self.run_cmd("index")
        self.assertEqual(self.read(OLD_DEV), before)
        self.assertFalse(os.path.exists(DEV))
        self.assertIn("signed_off: 1-requirements, 2-design, 3-development", self.read(STATE))
        self.assertIn("[← Development](3-development.md)", self.read(REVIEW))
        self.assertIn("3-development.md (signed off)", self.run_cmd("status", BUILD)[1])
        index = self.read("docs/development/README.md")
        self.assertIn("%s/3-development.md" % BUILD, index)
        self.review()
        code, text = self.run_cmd("check")
        self.assertEqual(code, 0, text)

    def test_an_abandoned_build_keeps_its_navigation(self):
        self.through_requirements()
        self.run_cmd("phase", "2-design")
        self.commit()
        code, text = self.run_cmd("abandon")
        self.assertEqual(code, 0, text)
        self.assertIn("· abandoned", self.read(DESIGN))
        self.patch(DESIGN, "Code →", "Development →")  # as an abandoned build from before the rename
        before = self.read(DESIGN)
        self.run_cmd("index")
        self.assertEqual(self.read(DESIGN), before)

    def test_a_new_build_links_to_code(self):
        self.through_development()
        self.run_cmd("phase", "4-review")
        self.assertIn("[← Code](3-code.md)", self.read(REVIEW))

    def accept_in(self, path):
        self.patch(path, "| # | Requirement | Demonstrated by | Verdict |\n|---|---|---|---|",
                   "| # | Requirement | Demonstrated by | Verdict |\n|---|---|---|---|\n"
                   "| M1 | Do the thing | `make demo` | Pass |")



class TestIterations(Base):
    """Builds made of iterations (plan stage 1): names, state files, status, check, and the
    commands that do not handle them yet refusing cleanly."""

    def iteration(self, name, build=NESTED, current=True, phase="2-design"):
        """An iteration folder, as `iteration new` will make it (stage 2)."""
        from europa_lib import docs, model
        folder = "docs/development/%s/%s" % (build, name)
        os.makedirs(folder, exist_ok=True)
        text = docs.template("iteration/0-iteration.md", {
            "ITERATION": name, "BUILD": build, "TITLE": name, "GATE": model.GATES[phase],
            "NEXT": "design it", "DATE": ISO_TODAY})
        self.write(folder + "/0-iteration.md", text.replace("phase: 2-design", "phase: " + phase))
        from europa_lib import nested
        nested.create_doc(layout.repo_root(), build, phase, name)
        if current:
            self.patch("docs/development/%s/0-build.md" % build, "iteration: \n",
                       "iteration: %s\n" % name)
        return folder

    def front(self, path):
        return state.read(path)[0]

    def test_new_makes_a_build_of_iterations(self):
        code, text = self.run_cmd("new", "thing")
        self.assertEqual(code, 0, text)
        fm = self.front(NESTED_STATE)
        self.assertEqual(fm["build"], NESTED)
        self.assertEqual(fm["phase"], "1-scope")
        self.assertEqual(fm["owner"], "t")
        self.assertEqual(fm["format"], "3")
        self.assertNotIn("size", fm)
        self.assertIn("next: europa phase 1-scope", text)
        self.assertTrue(os.path.exists("docs/project.md"))
        self.assertTrue(self.read(NESTED_STATE).startswith("---\nbuild: %s\niteration: \nphase: "
                                                          % NESTED))

    def test_new_refuses_a_name_that_exists(self):
        self.run_cmd("new", "thing")
        code, text = self.run_cmd("new", "thing")
        self.assertEqual(code, 1)
        self.assertIn("already exists", text)

    def test_new_refuses_small_builds_until_lite_exists(self):
        code, text = self.run_cmd("new", "thing", "--small")
        self.assertEqual(code, 1)
        self.assertIn("lite", text)
        self.assertEqual(layout.builds(layout.repo_root()), [])

    def test_new_refuses_a_bad_slug(self):
        code, _ = self.run_cmd("new", "Not A Slug")
        self.assertEqual(code, 1)

    def test_names_sort_by_date_among_old_ids(self):
        names = ["2026-12-07.main.b", "ST261021.main.01.a", "01-legacy", "2026-10-01.main.c"]
        self.assertEqual(sorted(names, key=build_id.sort_key),
                         ["01-legacy", "2026-10-01.main.c", "ST261021.main.01.a",
                          "2026-12-07.main.b"])

    def test_a_fresh_build_checks_clean_and_never_blocks_the_hook(self):
        self.run_cmd("new", "thing")
        code, text = self.run_cmd("check")
        self.assertEqual(code, 0, text)
        from europa_lib import cmd_check
        self.assertEqual(cmd_check.gate(layout.repo_root(), "t"), [])

    def test_status_shows_the_iteration_in_progress(self):
        self.run_cmd("new", "thing")
        self.assertIn("1-scope", self.run_cmd("status")[1])
        self.iteration("01-first", phase="3-code")
        self.patch(NESTED_DIR + "/01-first/0-iteration.md", "takes: \n", "takes: M1\nstep: verify\n")
        line = [l for l in self.run_cmd("status")[1].split("\n") if l.startswith(NESTED)][0]
        self.assertIn("01-first 3-code/verify", line)
        detail = self.run_cmd("status", NESTED)[1]
        self.assertIn("iteration:  01-first", detail)
        self.assertIn("01-first/ (in progress)", detail)
        self.assertIn("[x] 3-code.md", detail)
        self.assertIn("[ ] 5-publish.md", detail)

    def test_iterations_are_listed_in_number_order(self):
        self.run_cmd("new", "thing")
        for name in ("10-c", "02-b", "01-a"):
            self.iteration(name, current=False)
        os.makedirs(NESTED_DIR + "/notes")
        self.assertEqual(layout.iterations(layout.repo_root(), NESTED), ["01-a", "02-b", "10-c"])
        self.assertEqual(layout.iterations(layout.repo_root(), BUILD), [])

    def test_check_reads_each_iteration_state_file(self):
        self.run_cmd("new", "thing")
        self.iteration("01-first")
        text = self.run_cmd("check")[1]
        self.assertNotIn("C1 ", text)
        self.assertNotIn("C2 ", text)
        from europa_lib import cmd_check
        self.assertEqual(cmd_check.gate(layout.repo_root(), "t"), [])  # design under way
        self.patch(NESTED_DIR + "/01-first/0-iteration.md", "iteration: 01-first", "iteration: 01-wrong")
        self.patch(NESTED_DIR + "/01-first/0-iteration.md", "phase: 2-design", "phase: 1-scope")
        text = self.run_cmd("check")[1]
        self.assertIn("C2  01-first/0-iteration.md: iteration is '01-wrong'", text)
        self.assertIn("C1  01-first/0-iteration.md: phase '1-scope' is not one of", text)

    def test_check_refuses_an_iteration_that_is_not_there(self):
        self.run_cmd("new", "thing")
        self.patch(NESTED_STATE, "iteration: \n", "iteration: 01-missing\n")
        self.assertIn("01-missing", self.run_cmd("check")[1])

    def test_check_follows_links_inside_iterations(self):
        self.run_cmd("new", "thing")
        folder = self.iteration("01-first")
        self.write(folder + "/2-design.md", "# Design\n\n[scope](../1-scope.md)\n")
        self.assertIn("C15  01-first/2-design.md links to ../1-scope.md", self.run_cmd("check")[1])

    def test_the_build_is_known_from_inside_an_iteration(self):
        self.run_cmd("new", "thing")
        folder = self.iteration("01-first")
        root = layout.repo_root()
        self.assertEqual(layout.current_build(root, os.path.join(root, folder)), NESTED)

    def test_several_builds_in_progress_says_how_to_name_one(self):
        self.new_flat("old")
        self.run_cmd("new", "thing")
        with self.assertRaises(layout.LayoutError) as caught:
            layout.current_build(layout.repo_root())
        message = str(caught.exception)
        self.assertIn(NESTED, message)
        self.assertIn("europa check <build>", message)
        self.assertIn("inside the build's folder", message)

    def test_format_refuses_builds_of_iterations_cleanly(self):
        self.run_cmd("new", "thing")
        code, text = self.run_cmd("format", NESTED)
        self.assertEqual(code, 1)
        self.assertIn("format is for old flat builds only", text)

    def test_format_leaves_builds_of_iterations_alone(self):
        self.start()
        self.run_cmd("new", "thing")
        before = self.read(NESTED_STATE)
        self.run_cmd("format")
        self.assertEqual(self.read(NESTED_STATE), before)

    def test_index_lists_a_build_of_iterations(self):
        self.run_cmd("new", "thing")
        self.run_cmd("index")
        self.assertIn(NESTED, self.read("docs/development/README.md"))

    def test_an_iteration_state_file_leads_with_its_name(self):
        self.run_cmd("new", "thing")
        folder = self.iteration("01-first")
        fm, body = state.read(folder + "/0-iteration.md")
        fm["takes"] = ["M1", "S2"]
        text = state.render(fm, body)
        self.assertTrue(text.startswith("---\niteration: 01-first\nphase: 2-design\n"), text[:80])
        self.assertIn("\ntakes: M1, S2\n", text)
        self.assertEqual(state.render(*state.parse(text)), text)

    def test_a_finished_build_of_iterations_is_its_publish(self):
        from europa_lib import model
        done = {"format": "3", "signed_off": ["1-scope", "5-publish"]}
        self.assertTrue(model.finished(done))
        self.assertFalse(model.finished({"format": "3", "signed_off": ["1-scope"]}))
        self.assertFalse(model.finished(dict(done, format="2")))

    def test_the_kind_of_build_comes_from_its_format_not_its_name(self):
        root = layout.repo_root()
        self.run_cmd("new", "thing")
        self.assertTrue(layout.is_nested(root, NESTED))
        # the same folder, marked as made under the flat rules, is read as a flat build
        self.patch(NESTED_STATE, "format: 3", "format: 2")
        self.assertFalse(layout.is_nested(root, NESTED))
        self.assertIn("C1  front matter is missing size", self.run_cmd("check", NESTED)[1])
        # and an old-style name marked format 3 is read as a build of iterations
        self.start()
        self.patch(STATE, "format: 2", "format: 3")
        self.assertTrue(layout.is_nested(root, BUILD))

    def test_a_build_with_no_readable_state_is_read_as_flat(self):
        from europa_lib import model
        root = layout.repo_root()
        self.run_cmd("new", "thing")
        self.write(NESTED_STATE, "---\nbroken")
        self.assertFalse(layout.is_nested(root, NESTED))
        self.assertIn("C1", self.run_cmd("check", NESTED)[1])
        self.assertEqual(model.build_format({}), 1)
        self.assertEqual(model.build_format({"format": "x"}), 1)


ITER1 = NESTED_DIR + "/01-first"
ITER2 = NESTED_DIR + "/02-second"


class NestedFixtures(Base):
    """Builds made of iterations, brought to a given point with their documents filled in."""

    def scoped(self):
        self.run_cmd("new", "thing")
        self.good_brief()
        code, text = self.run_cmd("phase", "1-scope")
        self.assertEqual(code, 0, text)
        self.good_scope()
        code, text = self.run_cmd("signoff")
        self.assertEqual(code, 0, text)

    def good_scope(self, extra=()):
        """A scope that passes sign-off: agreed Musts, a Won't-have, an edit-log entry. extra adds
        rows like ("S1", "Should have")."""
        scope = NESTED_DIR + "/1-scope.md"
        self.patch(scope, "| M1 |  |  | proposed |",
                   "| M1 | Do the thing | `make demo` | 2026-12-07 |")
        for rid, section in extra:
            header = "### %s\n\n| # | Requirement | Accepted by | Agreed |\n|---|---|---|---|" % section
            self.patch(scope, header, header + "\n| %s | Do %s | `make demo` | 2026-12-07 |"
                       % (rid, rid))
        self.patch(scope, "| # | Deferred | Where it goes |\n|---|---|---|",
                   "| # | Deferred | Where it goes |\n|---|---|---|\n| W1 | Other thing | Later |")
        self.log(scope)

    def set_takes(self, folder, takes):
        path = folder + "/0-iteration.md"
        fm, body = state.read(path)
        fm["takes"] = list(takes)
        state.write(path, fm, body)

    def design_iteration(self, folder=ITER1, takes=("M1",)):
        """The design work of an iteration: what it takes, how each is met, evidence, edit log."""
        self.set_takes(folder, takes)
        rows = "".join("\n| %s | The thing doer |" % rid for rid in takes)
        self.patch(folder + "/2-design.md", "| # | Satisfied by |\n|---|---|",
                   "| # | Satisfied by |\n|---|---|" + rows)
        self.run_cmd("evidence", "echo proof")
        self.log(folder + "/2-design.md")

    def code_iteration(self, folder=ITER1, takes=("M1",)):
        rows = "".join("\n| %s | Do it | `make demo` | Pass |" % rid for rid in takes)
        header = "| # | Requirement | Demonstrated by | Verdict |\n|---|---|---|---|"
        self.patch(folder + "/3-code.md", header, header + rows)
        self.log(folder + "/3-code.md")

    def review_iteration(self, folder=ITER1, takes=("M1",), now="Pass", owed="—"):
        review = folder + "/4-review.md"
        header = ("| # | Requirement | After code | Now | Owed to publish |\n"
                  "|---|---|---|---|---|")
        rows = "".join("\n| %s | Do it | Pass | %s | %s |" % (rid, now, owed) for rid in takes)
        self.patch(review, header, header + rows)
        self.patch(review, "| # | Check | How | Result |\n|---|---|---|---|",
                   "| # | Check | How | Result |\n|---|---|---|---|\n"
                   "| F1 | It still starts | `make demo` | Pass |")
        self.patch(review, "## Next steps\n", "## Next steps\n\n- The next iteration.\n")
        self.log(review)

    def build_fm(self):
        return state.read(NESTED_STATE)[0]

    def iter_fm(self, folder=ITER1):
        return state.read(folder + "/0-iteration.md")[0]

    def through_iteration(self, slug="first", folder=ITER1, takes=("M1",)):
        """An iteration from new to its review signed off."""
        code, text = self.run_cmd("iteration", "new", slug)
        self.assertEqual(code, 0, text)
        work = {"2-design": self.design_iteration, "3-code": self.code_iteration,
                "4-review": self.review_iteration}
        for phase in ("2-design", "3-code", "4-review"):
            if phase != "2-design":
                code, text = self.run_cmd("phase", phase)
                self.assertEqual(code, 0, text)
            work[phase](folder, takes)
            self.commit()
            code, text = self.run_cmd("signoff")
            self.assertEqual(code, 0, text)


class TestIterationPhases(NestedFixtures):
    """Plan stage 2: phase and signoff at both levels, iteration new, one iteration at a time,
    and --reopen inside an iteration."""

    def test_scope_is_the_first_phase_and_its_signoff_points_at_an_iteration(self):
        self.run_cmd("new", "thing")
        code, text = self.run_cmd("phase", "1-scope")
        self.assertEqual(code, 0, text)
        self.assertIn("Phase 1: Scope", self.read(NESTED_DIR + "/1-scope.md"))
        self.assertIn("## Outcomes", self.read(NESTED_DIR + "/1-scope.md"))
        self.assertIn("model: opus", text)
        code, text = self.run_cmd("signoff")
        self.assertEqual(code, 1)  # the template's empty scope is not a scope
        for problem in ("C7  M1 has no requirement text", "C8  the Won't-have section is empty",
                        "C22  M1 is not agreed", "C19  1-scope.md has no dated entry"):
            self.assertIn(problem, text)
        self.good_scope()
        code, text = self.run_cmd("signoff")
        self.assertEqual(code, 0, text)
        fm = self.build_fm()
        self.assertEqual(fm["signed_off"], ["1-scope"])
        self.assertEqual(fm["status"], "signed-off")
        self.assertIn("europa iteration new", text)
        self.assertIn("claude --model opus", text)

    def test_an_iteration_needs_a_signed_off_scope(self):
        self.run_cmd("new", "thing")
        code, text = self.run_cmd("iteration", "new", "first")
        self.assertEqual(code, 1)
        self.assertIn("scope is not signed off", text)
        self.assertFalse(os.path.exists(ITER1))

    def test_iteration_new_starts_design_and_moves_the_build_to_iterating(self):
        self.scoped()
        code, text = self.run_cmd("iteration", "new", "first", "--title", "First part")
        self.assertEqual(code, 0, text)
        ifm = self.iter_fm()
        self.assertEqual(ifm["iteration"], "01-first")
        self.assertEqual(ifm["phase"], "2-design")
        self.assertIn("Iteration 01-first of build %s" % NESTED, self.read(ITER1 + "/2-design.md"))
        self.assertIn("# Iteration 01-first — First part", self.read(ITER1 + "/0-iteration.md"))
        fm = self.build_fm()
        self.assertEqual((fm["iteration"], fm["phase"], fm["status"]),
                         ("01-first", "iterating", "in-progress"))
        self.assertIn("01-first 2-design", self.run_cmd("status")[1])

    def test_one_iteration_at_a_time(self):
        self.scoped()
        self.run_cmd("iteration", "new", "first")
        code, text = self.run_cmd("iteration", "new", "second")
        self.assertEqual(code, 1)
        self.assertIn("01-first is still in progress", text)
        self.assertFalse(os.path.exists(ITER2))

    def test_an_iteration_runs_design_code_and_review_then_frees_the_build(self):
        self.scoped()
        self.run_cmd("iteration", "new", "first")
        code, text = self.run_cmd("phase", "3-code")
        self.assertEqual(code, 1)
        self.assertIn("2-design not signed off in 01-first", text)
        self.commit()
        code, text = self.run_cmd("signoff")
        self.assertEqual(code, 1)
        self.assertIn("C9  01-first: takes: lists no requirements", text)
        self.design_iteration()
        self.commit()
        code, text = self.run_cmd("signoff")
        self.assertEqual(self.iter_fm()["signed_off"], ["2-design"])
        self.assertIn("signed off 2-design in 01-first", text)
        self.assertIn("next: europa phase 3-code", text)
        self.assertIn("claude --model sonnet", text)
        self.run_cmd("phase", "3-code")
        self.assertEqual(self.iter_fm()["step"], "write")
        self.assertIn("01-first 3-code/write", self.run_cmd("status")[1])
        self.code_iteration()
        self.write(ITER1 + "/scratch.txt", "uncommitted")
        code, text = self.run_cmd("signoff")
        self.assertEqual(code, 1)
        self.assertIn("working tree is not clean", text)
        os.remove(ITER1 + "/scratch.txt")
        self.commit()
        self.run_cmd("signoff")
        self.assertEqual(self.iter_fm()["accepted"], self.head())
        self.run_cmd("phase", "4-review")
        self.assertNotIn("step", self.iter_fm())
        self.review_iteration()
        self.commit()
        code, text = self.run_cmd("signoff")
        self.assertEqual(code, 0, text)
        self.assertIn("iteration 01-first complete", text)
        fm = self.build_fm()
        self.assertEqual((fm["iteration"], fm["phase"], fm["status"]), ("", "iterating", "in-progress"))
        code, text = self.run_cmd("iteration", "new", "second")
        self.assertEqual(code, 0, text)
        self.assertTrue(os.path.exists(ITER2 + "/0-iteration.md"))

    def test_signoff_with_no_iteration_in_progress_says_what_to_do(self):
        self.scoped()
        self.through_iteration()
        code, text = self.run_cmd("signoff")
        self.assertEqual(code, 1)
        self.assertIn("europa iteration new <slug>", text)
        self.assertIn("europa phase 5-publish", text)

    def test_signoff_names_the_phase_in_progress(self):
        self.scoped()
        self.run_cmd("iteration", "new", "first")
        code, text = self.run_cmd("signoff", "--phase", "3-code")
        self.assertEqual(code, 1)
        self.assertIn("2-design is (iteration 01-first)", text)

    def test_evidence_and_next_follow_the_iteration_in_progress(self):
        self.scoped()
        self.run_cmd("iteration", "new", "first")
        code, text = self.run_cmd("evidence", "echo proof")
        self.assertEqual(code, 0, text)
        self.assertIn("$ echo proof", self.read(ITER1 + "/2-design.md"))
        self.run_cmd("next", "ask about the API")
        self.assertEqual(self.iter_fm()["next"], "ask about the API")
        self.assertNotEqual(self.build_fm()["next"], "ask about the API")

    def test_publish_waits_for_every_iteration_then_completes_the_build(self):
        self.scoped()
        self.run_cmd("iteration", "new", "first")
        code, text = self.run_cmd("phase", "5-publish")
        self.assertEqual(code, 1)
        self.assertIn("the review of 01-first", text)
        self.run_cmd("phase", "3-code", "--force")  # reach review quickly; forced is recorded
        self.assertIn("3-code", self.iter_fm()["forced"])
        self.run_cmd("phase", "4-review", "--force")
        self.review_iteration(takes=())
        self.commit()
        code, text = self.run_cmd("signoff")
        self.assertEqual(code, 0, text)
        # the forced iteration met nothing, so the scope is not covered (C27)
        code, text = self.run_cmd("phase", "5-publish")
        self.assertEqual(code, 1)
        self.assertIn("M1 is in the scope but nothing that passed review meets it", text)
        self.through_iteration("second", ITER2)
        code, text = self.run_cmd("phase", "5-publish")
        self.assertEqual(code, 0, text)
        self.assertTrue(os.path.exists(NESTED_DIR + "/5-publish.md"))
        self.assertIn("model: sonnet", text)
        self.log(NESTED_DIR + "/5-publish.md")
        self.commit()
        code, text = self.run_cmd("signoff")
        self.assertEqual(code, 0, text)
        self.assertIn("tagged build/%s" % NESTED, text)
        fm = self.build_fm()
        self.assertEqual(fm["signed_off"], ["1-scope", "5-publish"])
        from europa_lib import model
        self.assertTrue(model.finished(fm))
        with self.assertRaises(layout.LayoutError):
            layout.current_build(layout.repo_root())

    def test_publish_needs_an_iteration(self):
        self.scoped()
        code, text = self.run_cmd("phase", "5-publish")
        self.assertEqual(code, 1)
        self.assertIn("an iteration", text)

    def test_reopening_a_finished_iteration_from_publish(self):
        self.scoped()
        self.through_iteration()
        self.run_cmd("phase", "5-publish")
        code, text = self.run_cmd("phase", "3-code", "--iteration", "01-first")
        self.assertEqual(code, 1)
        self.assertIn("--reopen", text)
        code, text = self.run_cmd("phase", "3-code", "--reopen", "--iteration", "01-first")
        self.assertEqual(code, 0, text)
        ifm = self.iter_fm()
        self.assertEqual(ifm["signed_off"], ["2-design"])
        self.assertEqual(ifm["reopened"], ["3-code"])
        self.assertNotIn("accepted", ifm)
        self.assertEqual(ifm["step"], "write")
        fm = self.build_fm()
        self.assertEqual((fm["phase"], fm["iteration"]), ("iterating", "01-first"))
        self.assertNotIn("5-publish", fm["signed_off"])

    def test_only_one_iteration_even_when_reopening(self):
        self.scoped()
        self.through_iteration()
        self.run_cmd("iteration", "new", "second")
        code, text = self.run_cmd("phase", "4-review", "--reopen", "--iteration", "01-first")
        self.assertEqual(code, 1)
        self.assertIn("02-second is in progress", text)

    def test_reopening_the_scope_pauses_the_iteration(self):
        self.scoped()
        self.run_cmd("iteration", "new", "first")
        code, text = self.run_cmd("phase", "1-scope")
        self.assertEqual(code, 1)
        self.assertIn("--reopen", text)
        code, text = self.run_cmd("phase", "1-scope", "--reopen")
        self.assertEqual(code, 0, text)
        fm = self.build_fm()
        self.assertEqual((fm["phase"], fm["signed_off"]), ("1-scope", []))
        code, text = self.run_cmd("phase", "3-code", "--force")
        self.assertEqual(code, 1)
        self.assertIn("sign it off again", text)

    def test_phase_names_for_a_build_of_iterations(self):
        self.run_cmd("new", "thing")
        code, text = self.run_cmd("phase", "iterating")
        self.assertEqual(code, 1)
        self.assertIn("europa iteration new", text)
        code, text = self.run_cmd("phase", "1-requirements")
        self.assertEqual(code, 1)
        self.assertIn("1-scope, 2-design, 3-code, 4-review, 5-publish", text)

    def test_signoff_phase_flag_no_longer_reads_as_the_build(self):
        self.through_requirements()
        self.run_cmd("phase", "2-design")
        code, text = self.run_cmd("signoff", "--phase", "1-requirements")
        # before the fix the flag's value was read as the build, and its state file was missing
        self.assertNotIn("missing file", text)
        self.assertIn("C9  design never mentions M1", text)


class TestNestedChecks(NestedFixtures):
    """Plan stage 3: the checks split between the build and its iterations, and the new C27
    (coverage), C28 (one iteration in progress) and C29 (takes come from the scope)."""

    def codes(self):
        return self.run_cmd("check")[1]

    def two_musts(self):
        self.run_cmd("new", "thing")
        self.good_brief()
        self.run_cmd("phase", "1-scope")
        self.good_scope(extra=(("M2", "Must have"), ("S1", "Should have")))
        code, text = self.run_cmd("signoff")
        self.assertEqual(code, 0, text)

    def test_awaiting_is_not_a_result_in_a_build_of_iterations(self):
        """A build made of iterations holds results to the strict test, as a lite build does:
        "Awaiting…" is a placeholder (C17, C20, C24, C27)."""
        self.scoped()
        self.run_cmd("iteration", "new", "first")
        self.design_iteration()
        self.commit()
        self.run_cmd("signoff")
        self.run_cmd("phase", "3-code")
        header = "| # | Requirement | Demonstrated by | Verdict |\n|---|---|---|---|"
        self.patch(ITER1 + "/3-code.md", header,
                   header + "\n| M1 | Do it | `make demo` | Awaiting the developer's report |")
        self.log(ITER1 + "/3-code.md")
        self.assertIn("01-first: M1 has no acceptance verdict yet", self.codes())
        self.patch(ITER1 + "/3-code.md", "Awaiting the developer's report", "Pass")
        self.commit()
        code, text = self.run_cmd("signoff")
        self.assertEqual(code, 0, text)
        self.run_cmd("phase", "4-review")
        self.review_iteration(now="Awaiting the live check")
        self.patch(ITER1 + "/4-review.md", "| `make demo` | Pass |", "| `make demo` | Not run yet |")
        text = self.codes()
        self.assertIn("01-first: M1 has no verdict for the iteration as reviewed", text)
        self.assertIn("01-first: final acceptance row has no verdict yet", text)
        # an iteration signed off before this rule, with an awaited verdict, meets nothing
        fm, body = state.read(ITER1 + "/0-iteration.md")
        fm["signed_off"] = ["2-design", "3-code", "4-review"]
        fm["status"] = "signed-off"
        state.write(ITER1 + "/0-iteration.md", fm, body)
        from europa_lib import cmd_check
        self.assertIn("M1 is in the scope but nothing that passed review meets it",
                      str(cmd_check.coverage(layout.repo_root(), NESTED)))

    def test_an_old_flat_build_keeps_its_own_test_of_a_result(self):
        """Old flat builds' check output does not change, so "Awaiting…" still passes there."""
        self.through_design()
        self.run_cmd("phase", "3-code")
        self.accept(verdict="Awaiting the developer's report")
        self.assertNotIn("C17", self.run_cmd("check")[1])

    def test_a_build_through_two_iterations_checks_clean(self):
        self.two_musts()
        self.through_iteration("first", ITER1, takes=("M1",))
        self.through_iteration("second", ITER2, takes=("M2", "S1"))
        code, text = self.run_cmd("check")
        self.assertEqual(code, 0, text)

    def test_c8_a_wont_never_goes_to_another_build(self):
        self.scoped()
        scope = NESTED_DIR + "/1-scope.md"
        for where in ("Build 02", "the next build", "ST261130.main.01.gate", "2027-01-04.main.x"):
            self.patch(scope, "| W1 | Other thing | Later |", "| W1 | Other thing | %s |" % where)
            self.assertIn("C8  W1 goes to %r" % where, self.codes(), where)
            self.patch(scope, "| W1 | Other thing | %s |" % where, "| W1 | Other thing | Later |")
        for where in ("Later iteration", "Dropped", "EBS team", "Rebuilt later"):
            self.patch(scope, "| W1 | Other thing | Later |", "| W1 | Other thing | %s |" % where)
            self.assertNotIn("C8", self.codes(), where)
            self.patch(scope, "| W1 | Other thing | %s |" % where, "| W1 | Other thing | Later |")

    def test_c8_old_builds_may_still_defer_to_a_later_build(self):
        self.through_requirements()  # its Won't-have goes to "Build 02"
        self.assertNotIn("C8", self.codes())

    def test_c29_takes_must_come_from_the_scope(self):
        self.scoped()
        self.run_cmd("iteration", "new", "first")
        self.set_takes(ITER1, ["M1", "M9"])
        self.assertIn("C29  01-first: takes M9, which is not a Must, Should or Could in "
                      "1-scope.md", self.codes())

    def test_c29_holds_mid_phase(self):
        self.scoped()
        self.run_cmd("iteration", "new", "first")
        self.set_takes(ITER1, ["W1"])  # a Won't-have is not something to build
        from europa_lib import cmd_check
        self.assertIn("C29", [c for _, c, _ in cmd_check.gate(layout.repo_root(), "t")])

    def test_c9_the_design_names_what_it_takes(self):
        self.scoped()
        self.run_cmd("iteration", "new", "first")
        self.set_takes(ITER1, ["M1"])
        self.assertIn("C9  01-first: design never mentions M1", self.codes())
        self.design_iteration()
        self.assertNotIn("C9", self.codes())

    def test_c28_one_iteration_in_progress(self):
        self.scoped()
        self.run_cmd("iteration", "new", "first")
        os.makedirs(ITER2)
        self.write(ITER2 + "/0-iteration.md",
                   self.read(ITER1 + "/0-iteration.md").replace("01-first", "02-second"))
        text = self.codes()
        self.assertIn("C28  01-first, 02-second are all in progress", text)
        self.assertIn("C28  02-second is in progress but the build's iteration: does not name it",
                      text)

    def test_c28_the_pointer_names_a_real_unfinished_iteration(self):
        self.scoped()
        self.through_iteration()
        self.patch(NESTED_STATE, "iteration: \n", "iteration: 01-first\n")
        self.assertIn("C28  iteration: names 01-first, which is finished", self.codes())
        self.patch(NESTED_STATE, "iteration: 01-first\n", "iteration: 07-gone\n")
        self.assertIn("C28  iteration: names 07-gone, which is not an iteration folder", self.codes())

    def test_c17_an_iteration_accepts_the_musts_it_takes(self):
        self.two_musts()
        self.run_cmd("iteration", "new", "first")
        self.design_iteration(takes=("M1", "S1"))
        self.commit()
        self.run_cmd("signoff")
        self.run_cmd("phase", "3-code")
        text = self.codes()
        self.assertIn("C17  01-first: M1 has no row in the acceptance table", text)
        self.assertNotIn("M2", text)  # another iteration's Must is not this one's to accept

    def test_c24_review_covers_what_the_iteration_takes(self):
        self.scoped()
        self.run_cmd("iteration", "new", "first")
        self.design_iteration()
        self.run_cmd("phase", "3-code", "--force")
        self.run_cmd("phase", "4-review", "--force")
        self.review_iteration(takes=())
        self.assertIn("C24  01-first: M1 has no row in Requirements met", self.codes())

    def test_c27_publish_needs_every_requirement_met(self):
        self.two_musts()
        self.through_iteration("first", ITER1, takes=("M1",))
        code, text = self.run_cmd("phase", "5-publish")
        self.assertEqual(code, 1)
        self.assertIn("M2 is in the scope but nothing that passed review meets it", text)
        self.assertIn("S1 is in the scope", text)
        code, text = self.run_cmd("phase", "5-publish", "--force")
        self.assertEqual(code, 0, text)
        self.assertIn("5-publish", self.build_fm()["forced"])
        self.log(NESTED_DIR + "/5-publish.md")
        self.commit()
        code, text = self.run_cmd("signoff")  # forced in, but sign-off still wants coverage
        self.assertEqual(code, 1)
        self.assertIn("C27", text)

    def test_c27_a_failed_verdict_does_not_meet_a_requirement(self):
        self.scoped()
        self.run_cmd("iteration", "new", "first")
        self.design_iteration()
        self.run_cmd("phase", "3-code", "--force")
        self.run_cmd("phase", "4-review", "--force")
        self.code_iteration()
        self.review_iteration(now="Fail -- crashes on save")
        self.commit()
        code, text = self.run_cmd("signoff")
        self.assertEqual(code, 0, text)
        code, text = self.run_cmd("phase", "5-publish")
        self.assertEqual(code, 1)
        self.assertIn("M1 is in the scope but nothing that passed review meets it", text)

    def test_c27_is_not_checked_before_publish(self):
        self.two_musts()
        self.through_iteration("first", ITER1, takes=("M1",))
        self.assertNotIn("C27", self.codes())

    def test_c25_what_a_review_owes_publish_is_tested_there(self):
        self.scoped()
        code, text = self.run_cmd("iteration", "new", "first")
        for phase in ("2-design", "3-code", "4-review"):
            if phase != "2-design":
                self.run_cmd("phase", phase)
            {"2-design": self.design_iteration, "3-code": self.code_iteration,
             "4-review": lambda: self.review_iteration(owed="Check the live email")}[phase]()
            self.commit()
            code, text = self.run_cmd("signoff")
            self.assertEqual(code, 0, text)
        self.run_cmd("phase", "5-publish")
        text = self.codes()
        self.assertIn("C25  the review of 01-first owes M1 to publish", text)
        self.patch(NESTED_DIR + "/5-publish.md", "| # | Check | Result |\n|---|---|---|",
                   "| # | Check | Result |\n|---|---|---|\n| M1 | The live email arrives | Pass |")
        self.assertNotIn("C25", self.codes())

    def test_c11_an_iteration_may_use_the_builds_questions_and_its_own(self):
        self.scoped()
        self.run_cmd("iteration", "new", "first")
        self.patch(ITER1 + "/2-design.md", "## Part 1 — Research\n",
                   "## Part 1 — Research\n\nSee O1 and O2.\n")
        text = self.codes()
        self.assertIn("C11  01-first: O1 is referenced", text)
        table = "| # | Question | Status |\n|---|---|---|"
        self.patch(NESTED_STATE, table, table + "\n| O1 | The build's | Open |")
        self.patch(ITER1 + "/0-iteration.md", table, table + "\n| O2 | The iteration's | Open |")
        self.assertNotIn("C11", self.codes())

    def test_an_abandoned_iteration_is_held_to_bookkeeping_only(self):
        self.scoped()
        self.run_cmd("iteration", "new", "first")
        self.set_takes(ITER1, ["M1"])
        self.patch(ITER1 + "/0-iteration.md", "status: in-progress", "status: abandoned")
        text = self.codes()
        self.assertNotIn("C9", text)
        self.assertNotIn("C10", text)

    def test_the_hook_reads_the_iterations_status(self):
        self.scoped()
        self.run_cmd("iteration", "new", "first")
        from europa_lib import cmd_check
        root = layout.repo_root()
        self.assertEqual(cmd_check.gate(root, "t"), [])  # design under way: not a gate crossed
        self.patch(ITER1 + "/0-iteration.md", "status: in-progress", "status: awaiting-signoff")
        self.assertIn("C9", [c for _, c, _ in cmd_check.gate(root, "t")])

    def test_c16_a_test_command_once_an_iteration_is_coding(self):
        self.scoped()
        self.patch("docs/project.md", "| test | python3 |", "| test | — |")
        self.run_cmd("iteration", "new", "first")
        self.assertNotIn("C16", self.codes())
        self.run_cmd("phase", "3-code", "--force")
        self.assertIn("C16", self.codes())


class TestDamage(NestedFixtures):
    """C33 and C34: a document a bad write emptied or cut short, and a requirement that vanished
    without a word, are reported as damage to restore, not as work to write."""

    SCOPE = NESTED_DIR + "/1-scope.md"

    def drafted(self):
        self.run_cmd("new", "thing")
        self.good_brief()
        self.run_cmd("phase", "1-scope")
        self.good_scope(extra=(("M2", "Must have"),))
        text = self.run_cmd("check")[1]
        self.assertNotIn("C33", text)
        self.assertNotIn("C34", text)

    def test_an_emptied_scope_is_damage_and_names_what_it_held(self):
        self.drafted()
        self.write(self.SCOPE, "")
        text = self.run_cmd("check")[1]
        self.assertIn("C33  1-scope.md is empty. Restore it", text)
        self.assertIn("C34  M1, M2, W1 were in 1-scope.md and are gone", text)
        for code in ("C7", "C8", "C19"):
            self.assertNotIn(code, text, "the loss is not work still to write")

    def test_a_scope_cut_short_is_damage(self):
        self.drafted()
        text = self.read(self.SCOPE)
        self.write(self.SCOPE, text[:text.index("### Won't have")])
        found = self.run_cmd("check")[1]
        self.assertIn("C33  1-scope.md ends without its 'edit log' heading", found)
        self.assertIn("won't have", found)
        self.assertIn("C34  W1 was in 1-scope.md", found)

    def test_a_row_deleted_without_a_word_fails_until_the_edit_log_says_why(self):
        self.drafted()
        self.write(self.SCOPE, "\n".join(l for l in self.read(self.SCOPE).split("\n")
                                         if not l.startswith("| M2 |")))
        self.assertIn("C34  M2 was in 1-scope.md and is gone", self.run_cmd("check")[1])
        self.patch(self.SCOPE, "## Edit log\n",
                   "## Edit log\n\n- **2026-12-11** — M2 dropped: the developer ruled it out\n")
        self.assertNotIn("C34", self.run_cmd("check")[1])

    def test_an_emptied_state_file_is_damage_alone_and_the_gate_blocks_it(self):
        from europa_lib import cmd_check
        self.drafted()
        self.write(NESTED_STATE, "")
        text = self.run_cmd("check")[1]
        self.assertIn("C33  0-build.md is empty", text)
        self.assertNotIn("C1 ", text)
        self.assertIn("C33", [code for _, code, _ in cmd_check.gate(layout.repo_root(), "t")])

    def test_a_heading_with_an_aside_still_counts(self):
        self.drafted()
        self.patch(self.SCOPE, "## Edit log\n", "## Edit log — what changed, and why\n")
        self.assertNotIn("C33", self.run_cmd("check")[1])


class TestAdopt(NestedFixtures):
    """Old flat builds adopted as iterations, going live with the build."""

    def old_reviewed(self, owed="—"):
        """An old flat build, its review signed off, waiting at publish's door."""
        self.through_development()
        self.review(owed=owed)
        self.commit()
        code, text = self.run_cmd("signoff", BUILD)
        self.assertEqual(code, 0, text)

    def adopting(self, cite=ID + "/M1", owed="—"):
        """The old build, and a new build whose signed-off scope cites what it met."""
        self.old_reviewed(owed)
        self.run_cmd("new", "thing")
        self.run_cmd("phase", "1-scope", NESTED)
        self.good_scope()
        self.patch(NESTED_DIR + "/1-scope.md", "| M1 | Do the thing |", "| M1 | Do the thing, as %s |"
                   % cite)
        self.commit()
        code, text = self.run_cmd("signoff", NESTED)
        self.assertEqual(code, 0, text)

    def adopt(self, *names):
        return self.run_cmd("iteration", "adopt", *(names or (BUILD,)), NESTED)

    def test_adopt_records_the_old_build_and_starts_iterating(self):
        self.adopting()
        code, text = self.adopt()
        self.assertEqual(code, 0, text)
        fm = self.build_fm()
        self.assertEqual(fm["adopted"], [BUILD])
        self.assertEqual(fm["phase"], "iterating")
        self.assertIn("%s/M1" % ID, text)
        self.assertEqual(self.adopt()[0], 0)  # again: already adopted, nothing changes
        self.assertEqual(self.build_fm()["adopted"], [BUILD])
        self.assertEqual(self.run_cmd("check", NESTED)[0], 0)

    def test_an_old_build_can_be_named_by_its_id(self):
        self.adopting()
        code, text = self.adopt(ID)
        self.assertEqual(code, 0, text)
        self.assertEqual(self.build_fm()["adopted"], [BUILD])

    def test_adopt_needs_a_signed_off_scope(self):
        self.old_reviewed()
        self.run_cmd("new", "thing")
        code, text = self.adopt()
        self.assertEqual(code, 1)
        self.assertIn("scope is not signed off", text)

    def test_adopt_needs_the_old_review_signed_off(self):
        self.through_development()
        self.run_cmd("new", "thing")
        self.run_cmd("phase", "1-scope", NESTED)
        self.good_scope()
        self.run_cmd("signoff", NESTED)
        code, text = self.adopt()
        self.assertEqual(code, 1)
        self.assertIn("has not signed off its review", text)

    def test_adopt_refuses_a_build_that_went_live_on_its_own(self):
        self.adopting()
        fm, body = state.read(STATE)
        fm["signed_off"] = fm["signed_off"] + ["5-publish"]
        state.write(STATE, fm, body)
        code, text = self.adopt()
        self.assertEqual(code, 1)
        self.assertIn("%s is complete: it signed off its own publish" % BUILD, text)
        self.patch(NESTED_STATE, "format: 3\n", "format: 3\nadopted: %s\n" % BUILD)
        self.assertIn("C30  %s is complete" % BUILD, self.run_cmd("check", NESTED)[1])

    def test_adopt_refuses_what_is_not_an_old_build(self):
        self.adopting()
        for name, says in (("nothing.here", "no build named"), (NESTED, "name one build")):
            code, text = self.run_cmd("iteration", "adopt", name, NESTED)
            self.assertEqual(code, 1, name)
            self.assertIn(says, text, name)

    def test_a_build_goes_live_once(self):
        self.adopting()
        self.adopt()
        code, text = self.run_cmd("new", "other")
        other = "%s.main.other" % ISO_TODAY
        scope = "docs/development/%s/1-scope.md" % other
        self.run_cmd("phase", "1-scope", other)
        self.patch(scope, "| M1 |  |  | proposed |", "| M1 | Do it | demo | 2026-12-07 |")
        self.patch(scope, "| # | Deferred | Where it goes |\n|---|---|---|",
                   "| # | Deferred | Where it goes |\n|---|---|---|\n| W1 | X | Dropped |")
        self.log(scope)
        self.run_cmd("signoff", other)
        code, text = self.run_cmd("iteration", "adopt", BUILD, other)
        self.assertEqual(code, 1)
        self.assertIn("already adopted by %s" % NESTED, text)

    def test_c27_an_adopted_build_meets_what_the_scope_cites(self):
        self.adopting()
        self.adopt()
        code, text = self.run_cmd("phase", "5-publish", NESTED)
        self.assertEqual(code, 0, text)

    def test_c27_an_uncited_requirement_is_not_met(self):
        self.adopting(cite="nothing in particular")
        self.adopt()
        code, text = self.run_cmd("phase", "5-publish", NESTED)
        self.assertEqual(code, 1)
        self.assertIn("M1 is in the scope but nothing that passed review meets it", text)

    def test_c27_says_why_a_citation_does_not_count(self):
        self.adopting(cite=ID + "/M7")
        self.adopt()
        text = self.run_cmd("phase", "5-publish", NESTED)[1]
        self.assertIn("%s/M7 has no row in that build's Requirements met" % ID, text)

    def test_c25_what_an_adopted_review_owes_is_cited_in_the_delivery_test(self):
        self.adopting(owed="Check it on live")
        self.adopt()
        self.run_cmd("phase", "5-publish", NESTED)
        publish = NESTED_DIR + "/5-publish.md"
        self.assertIn("C25  the review of %s owes %s/M1 to publish" % (ID, ID),
                      self.run_cmd("check", NESTED)[1])
        self.patch(publish, "| # | Check | Result |\n|---|---|---|",
                   "| # | Check | Result |\n|---|---|---|\n| 1 | M1 on live | Pass |")
        self.assertIn("C25", self.run_cmd("check", NESTED)[1], "a bare M1 is ambiguous")
        self.patch(publish, "| 1 | M1 on live | Pass |", "| 1 | %s/M1 on live | Pass |" % ID)
        self.assertNotIn("C25", self.run_cmd("check", NESTED)[1])

    def test_publish_closes_the_adopted_builds(self):
        self.adopting()
        self.adopt()
        self.run_cmd("phase", "5-publish", NESTED)
        self.log(NESTED_DIR + "/5-publish.md")
        self.commit()
        code, text = self.run_cmd("signoff", NESTED)
        self.assertEqual(code, 0, text)
        self.assertIn("closed %s" % BUILD, text)
        self.assertIn("push the tags: git push", text)
        old = state.read(STATE)[0]
        from europa_lib import model, cmd_check
        self.assertTrue(model.finished(old))
        self.assertEqual(old["published_by"], NESTED)
        self.assertEqual(old["status"], "signed-off")
        tags = subprocess.run(["git", "tag", "--list"], capture_output=True, text=True).stdout
        self.assertEqual(sorted(tags.split()), sorted(["build/" + BUILD, "build/" + NESTED]))
        self.assertFalse(os.path.exists(PUBLISH), "the old build gets no publish document")
        code, text = self.run_cmd("check")
        self.assertEqual(code, 0, text)
        self.assertEqual(cmd_check.gate(layout.repo_root(), "t"), [])

    def test_c30_published_by_names_the_build_that_adopted_it(self):
        self.old_reviewed()
        self.run_cmd("new", "thing")
        fm, body = state.read(STATE)
        fm["published_by"] = NESTED
        state.write(STATE, fm, body)
        self.assertIn("C30  published_by names %s, which does not adopt this build" % NESTED,
                      self.run_cmd("check", BUILD)[1])

    def test_c30_adopted_names_a_real_reviewed_old_build(self):
        self.run_cmd("new", "thing")
        self.patch(NESTED_STATE, "format: 3\n", "format: 3\nadopted: gone.build\n")
        self.assertIn("C30  gone.build is not a build in this repository",
                      self.run_cmd("check", NESTED)[1])


    def test_an_adopted_build_waits_on_its_adopter(self):
        self.adopting()
        self.adopt()
        root = layout.repo_root()
        self.assertEqual(layout.current_build(root), NESTED, "the adopted build is not in progress")
        row = [l for l in self.run_cmd("status")[1].split("\n") if l.startswith(BUILD)][0]
        self.assertIn("adopted", row)
        self.assertIn("goes live with %s" % NESTED, row)
        self.assertIn("adopted %s (review signed off)" % BUILD, self.run_cmd("status", NESTED)[1])
        readme = self.read("docs/development/README.md")
        self.assertIn("| adopted | — | goes live with [%s](%s/0-build.md) |" % (NESTED, NESTED),
                      readme)
        self.assertIn("Adopted: [%s](../%s/0-build.md)" % (ID, BUILD),
                      self.read(NESTED_DIR + "/1-scope.md"))
        self.assertNotIn("C15", self.run_cmd("check", NESTED)[1])


class TestAbandonIterations(NestedFixtures):
    """Plan stage 5: abandon a build made of iterations, or one of its iterations."""

    def started(self):
        self.scoped()
        self.commit()
        self.run_cmd("iteration", "new", "first")
        self.design_iteration()
        self.write("code.py", "print('one')\n")
        self.commit()

    def test_abandon_an_iteration_rolls_back_its_code_and_frees_the_build(self):
        self.started()
        code, text = self.run_cmd("abandon", "--iteration", "01")
        self.assertEqual(code, 0, text)
        self.assertFalse(os.path.exists("code.py"))
        self.assertTrue(os.path.exists(ITER1 + "/2-design.md"), "documents are the record")
        self.assertEqual(self.iter_fm()["status"], "abandoned")
        self.assertIn("rolled_back", self.iter_fm())
        self.assertEqual(self.build_fm()["iteration"], "")
        self.assertIn("M1 now met by nothing", text)
        self.commit()
        code, text = self.run_cmd("iteration", "new", "second")
        self.assertEqual(code, 0, text)
        self.assertNotIn("C9", self.run_cmd("check")[1].split("02-second")[0])

    def test_an_abandoned_iteration_meets_nothing(self):
        self.started()
        self.run_cmd("abandon", "--iteration", "01-first")
        self.commit()
        code, text = self.run_cmd("phase", "5-publish")
        self.assertEqual(code, 1)
        self.assertIn("M1 is in the scope but nothing that passed review meets it", text)

    def test_a_finished_iteration_is_not_abandoned(self):
        self.scoped()
        self.through_iteration()
        code, text = self.run_cmd("abandon", "--iteration", "01")
        self.assertEqual(code, 1)
        self.assertIn("passed review", text)

    def test_dry_run_changes_nothing(self):
        self.started()
        code, text = self.run_cmd("abandon", "--iteration", "01", "--dry-run")
        self.assertEqual(code, 0, text)
        self.assertIn("roll back A code.py", text)
        self.assertTrue(os.path.exists("code.py"))
        self.assertEqual(self.iter_fm()["status"], "in-progress")

    def test_an_old_build_has_no_iterations_to_abandon(self):
        self.start()
        self.commit()
        code, text = self.run_cmd("abandon", "--iteration", "01")
        self.assertEqual(code, 1)
        self.assertIn("no iterations", text)

    def test_abandon_the_whole_build(self):
        self.started()
        code, text = self.run_cmd("abandon")
        self.assertEqual(code, 0, text)
        self.assertFalse(os.path.exists("code.py"))
        self.assertEqual(self.build_fm()["status"], "abandoned")
        self.assertEqual(self.iter_fm()["status"], "abandoned")
        self.commit()
        code, text = self.run_cmd("check")
        self.assertEqual(code, 0, text)


class TestNestedNavigation(NestedFixtures):
    """Plan stage 6: status, index and navigation for builds made of iterations."""

    def coding(self):
        self.scoped()
        self.run_cmd("iteration", "new", "first")
        self.design_iteration()
        self.commit()
        self.run_cmd("signoff")
        self.run_cmd("phase", "3-code")

    def nav(self, path):
        text = self.read(path)
        return text[text.index("<!-- europa:nav -->"):text.index("<!-- /europa:nav -->")]

    def test_the_scope_links_to_the_build_and_its_iterations(self):
        self.coding()
        nav = self.nav(NESTED_DIR + "/1-scope.md")
        self.assertIn("Phase 1 of 5: Scope · signed off", nav)
        self.assertIn("[State](0-build.md)", nav)
        self.assertIn("Iterations: [01-first](01-first/0-iteration.md)", nav)
        self.assertIn("Publish →", nav)
        self.assertNotIn("[Publish →]", nav, "no link to a document that is not there")
        self.assertIn("[All builds](../README.md)", nav)

    def test_an_iteration_document_says_where_it_is(self):
        self.coding()
        design = self.nav(ITER1 + "/2-design.md")
        self.assertIn("Iteration 01-first — First · Phase 2 of 5: Design · signed off", design)
        self.assertIn("[← Scope](../1-scope.md)", design)
        self.assertIn("[Iteration](0-iteration.md) · [Build](../0-build.md)", design)
        self.assertIn("[Code →](3-code.md)", design)
        self.assertIn("[All builds](../../README.md)", design)
        code = self.nav(ITER1 + "/3-code.md")
        self.assertIn("Phase 3 of 5: Code · in progress", code)
        self.assertIn("[← Design](2-design.md)", code)
        self.assertIn("Review →", code)
        self.assertNotIn("C15", self.run_cmd("check")[1])

    def test_review_leads_to_publish_once_it_exists(self):
        self.scoped()
        self.through_iteration()
        self.assertNotIn("[Publish →]", self.nav(ITER1 + "/4-review.md"))
        self.run_cmd("phase", "5-publish")
        self.assertIn("[Publish →](../5-publish.md)", self.nav(ITER1 + "/4-review.md"))
        publish = self.nav(NESTED_DIR + "/5-publish.md")
        self.assertIn("Phase 5 of 5: Publish · in progress", publish)
        self.assertIn("[← Scope](1-scope.md)", publish)

    def test_the_index_lists_iterations_under_their_build(self):
        self.coding()
        readme = self.read("docs/development/README.md")
        self.assertIn("| ↳ [Iteration 01-first — First](%s/01-first/0-iteration.md) | 3-code |"
                      % NESTED, readme)
        self.assertIn("- Scope — [%s](%s/1-scope.md) ✓" % (NESTED, NESTED), readme)
        self.assertNotIn("Requirements —", readme, "no old builds, so no requirements phase")
        self.assertIn("[%s/01-first](%s/01-first/2-design.md) ✓" % (NESTED, NESTED), readme)
        self.assertIn("[%s/01-first](%s/01-first/3-code.md)" % (NESTED, NESTED), readme)
        self.assertNotIn("C15", self.run_cmd("check")[1])

    def test_index_twice_changes_nothing(self):
        self.coding()
        self.run_cmd("index")
        self.assertIn("already current", self.run_cmd("index")[1])

    def test_an_abandoned_iteration_keeps_its_last_navigation(self):
        self.coding()
        self.commit()
        self.run_cmd("abandon", "--iteration", "01")
        nav = self.nav(ITER1 + "/3-code.md")
        self.assertIn("abandoned", nav)
        self.commit()
        self.run_cmd("iteration", "new", "second")
        self.assertEqual(self.nav(ITER1 + "/3-code.md"), nav)


# A lite build, as new --lite makes it on branch main
LITE = NESTED
LITE_DIR = NESTED_DIR
LITE_STATE = NESTED_STATE
# A lite scope that passes C7 and C8: one Must, one Won't-have with a destination.
LITE_SCOPE = ("## Requirements\n\n### Must have\n\n| # | Requirement | Accepted by |\n"
              "|---|---|---|\n| M1 | Do it | demo |\n\n### Won't have\n\n"
              "| # | Deferred | Where it goes |\n|---|---|---|\n| W1 | Export | Dropped |\n")


class TestLiteLayout(Base):
    """Lite builds, stage 1: layout and state. One folder, five phases, format 4."""

    def lite(self):
        code, text = self.run_cmd("new", "thing", "--lite", "--title", "Thing")
        self.assertEqual(code, 0, text)
        return text

    def set_state(self, **keys):
        fm, body = state.read(LITE_STATE)
        for key, value in keys.items():
            fm[key] = value
        state.write(LITE_STATE, fm, body)

    def doc(self, phase, extra=""):
        """A phase document as the lite phase will make it: a title and a dated edit log."""
        self.write("%s/%s.md" % (LITE_DIR, phase),
                   "# Build %s — Phase\n\n%s\n## Edit log\n\n- **2026-12-07** — written\n"
                   % (LITE, extra))

    def test_new_lite_makes_one_folder_at_format_4(self):
        text = self.lite()
        self.assertIn("(a lite build)", text)
        fm, body = state.read(LITE_STATE)
        self.assertEqual(fm["format"], "4")
        self.assertEqual(fm["phase"], "1-scope")
        self.assertNotIn("iteration", fm, "a lite build has no iteration layer")
        self.assertNotIn("size", fm)
        self.assertNotIn("standards", fm, "a lite build never audits")
        self.assertIn("scope as a whole", fm["gate"])
        self.assertIn("A lite\nbuild: one piece of work", body)
        from europa_lib import model
        self.assertTrue(model.is_lite(fm))
        self.assertFalse(model.has_iterations(fm))
        self.assertEqual(model.phases(fm), model.LITE_PHASES)
        self.assertEqual(layout.iterations(layout.repo_root(), LITE), [])
        self.assertEqual(self.run_cmd("check")[0], 0, self.run_cmd("check")[1])

    def test_small_is_retired_and_points_at_lite(self):
        code, text = self.run_cmd("new", "thing", "--small")
        self.assertEqual(code, 1)
        self.assertIn("--lite", text)

    def test_status_shows_a_lite_build(self):
        self.lite()
        text = self.run_cmd("status")[1]
        self.assertIn("1-scope (lite)", text)
        self.assertNotIn("older format", text, "format 4 is not behind format 2")
        detail = self.run_cmd("status", LITE)[1]
        self.assertIn("a lite build", detail)
        for name in ("1-scope.md", "2-design.md", "3-code.md", "4-review.md", "5-publish.md"):
            self.assertIn(name, detail)
        self.assertNotIn("1-requirements.md", detail)

    def test_a_lite_build_is_the_current_build(self):
        self.lite()
        code, text = self.run_cmd("next", "talk to the developer")
        self.assertEqual(code, 0, text)
        self.assertEqual(state.read(LITE_STATE)[0]["next"], "talk to the developer")

    def test_index_and_navigation_show_a_lite_build(self):
        self.lite()
        self.doc("1-scope")
        self.doc("2-design")
        self.set_state(phase="2-design", signed_off=["1-scope"])
        self.run_cmd("index")
        readme = self.read("docs/development/README.md")
        self.assertIn("| 2-design (lite) |", readme)
        self.assertIn("- Scope — [%s](%s/1-scope.md) ✓" % (LITE, LITE), readme)
        self.assertIn("- Design — [%s](%s/2-design.md)" % (LITE, LITE), readme)
        self.assertNotIn("Requirements —", readme)
        nav = self.read(LITE_DIR + "/2-design.md")
        self.assertIn("· Lite build · Phase 2 of 5: Design · in progress", nav)
        self.assertIn("[← Scope](1-scope.md)", nav)
        self.assertIn("[State](0-build.md)", nav)
        self.assertIn("Code →", nav)
        self.assertNotIn("(3-code.md)", nav, "no link to a document not made yet")
        self.assertIn("Phase 1 of 5: Scope · signed off", self.read(LITE_DIR + "/1-scope.md"))
        self.assertIn("already current", self.run_cmd("index")[1])

    def test_check_holds_a_lite_build_to_its_own_phases(self):
        self.lite()
        self.doc("2-design")
        self.set_state(phase="2-design")
        text = self.run_cmd("check", LITE)[1]
        self.assertIn("C5  in 2-design but 1-scope never signed off", text)
        self.set_state(signed_off=["1-scope"])
        self.assertIn("C6  1-scope.md does not exist", self.run_cmd("check", LITE)[1])
        self.doc("1-scope", LITE_SCOPE)
        self.doc("2-design", "M1 is met by it.\n\n### Checks\n\n"
                             "| # | Check | Likelihood | Impact | Who |\n|---|---|---|---|---|\n"
                             "| M1 | it works | 1 | 1 | Agent |\n\n## Evidence\n\n```console\n"
                             "$ true\n```\n")
        self.assertEqual(self.run_cmd("check", LITE)[0], 0, self.run_cmd("check", LITE)[1])
        self.set_state(phase="iterating")
        self.assertIn("phase 'iterating' is not one of 1-scope, 2-design", self.run_cmd("check", LITE)[1])
        self.set_state(phase="2-design", version="none")
        self.assertIn("versions are gone", self.run_cmd("check", LITE)[1])

    def test_the_flat_rules_do_not_reach_a_lite_build(self):
        """Format 4 is past format 2, but a lite build is not an old flat build: no 1-requirements,
        no Agreed column, no size."""
        self.lite()
        self.doc("1-scope", "## Requirements\n\n### Must have\n\n| # | Requirement | Accepted by |\n"
                            "|---|---|---|\n| M1 | Do it | demo |\n")
        self.set_state(signed_off=["1-scope"], phase="2-design")
        self.doc("2-design")
        text = self.run_cmd("check", LITE)[1]
        for code in ("C22", "C1  front matter is missing size", "1-requirements"):
            self.assertNotIn(code, text)

    def test_format_leaves_a_lite_build_alone(self):
        self.lite()
        code, text = self.run_cmd("format", LITE)
        self.assertEqual(code, 1)
        self.assertIn("is a lite build", text)
        self.run_cmd("format", "--upgrade")
        self.assertEqual(state.read(LITE_STATE)[0]["format"], "4")

    def test_a_lite_build_is_not_adopted(self):
        self.lite()
        from europa_lib import cmd_check
        self.assertIn("is a lite build; only old flat builds are adopted",
                      cmd_check.adoption_problem(layout.repo_root(), LITE))

    def test_candidates_draw_on_a_finished_lite_build(self):
        self.lite()
        for phase in ("1-scope", "2-design", "3-code", "4-review", "5-publish"):
            self.doc(phase)
        self.patch(LITE_DIR + "/1-scope.md", "## Edit log",
                   "| # | Deferred | Where it goes |\n|---|---|---|\n"
                   "| W1 | Export to PDF | Someone else's system |\n| W2 | Colours | Dropped |\n\n"
                   "## Edit log")
        self.patch(LITE_DIR + "/4-review.md", "## Edit log",
                   "## Next steps\n\nNothing left in this build.\n\n## Edit log")
        self.set_state(phase="5-publish", status="signed-off",
                       signed_off=["1-scope", "2-design", "3-code", "4-review", "5-publish"])
        text = self.run_cmd("candidates")[1]
        self.assertIn("from %s" % LITE, text)
        self.assertIn("W1  Export to PDF", text)
        self.assertNotIn("Colours", text, "a dropped Won't-have is settled")
        self.assertIn("Nothing left in this build.", text)


class TestLitePhases(Base):
    """Lite builds, stage 2: every phase and gate, signed off at the build's own level."""

    def lite(self):
        code, text = self.run_cmd("new", "thing", "--lite", "--title", "Thing")
        self.assertEqual(code, 0, text)
        self.good_brief()

    def doc(self, phase):
        return "%s/%s.md" % (LITE_DIR, phase)

    def enter(self, phase):
        code, text = self.run_cmd("phase", phase)
        self.assertEqual(code, 0, text)
        self.log(self.doc(phase))
        self.fill(phase)
        return text

    def fill(self, phase):
        """What the phase writes, enough for its gate: one Must, checked by the agent with
        evidence, nothing changed in review, nothing owed to publish."""
        path = self.doc(phase)
        rated = "| # | Check | Likelihood | Impact | Who | Result |\n|---|---|---|---|---|---|"
        if phase == "1-scope":
            self.patch(path, "| M1 |  |  |", "| M1 | Do the thing | demo |")
            self.patch(path, "| # | Deferred | Where it goes |\n|---|---|---|",
                       "| # | Deferred | Where it goes |\n|---|---|---|\n| W1 | Export | Dropped |")
        elif phase == "2-design":
            self.patch(path, "| # | Satisfied by |\n|---|---|",
                       "| # | Satisfied by |\n|---|---|\n| M1 | The thing doer |")
            self.patch(path, "| # | Check | Likelihood | Impact | Who |\n|---|---|---|---|---|",
                       "| # | Check | Likelihood | Impact | Who |\n|---|---|---|---|---|\n"
                       "| M1 | the thing is done | 1 | 2 | Agent |")
            self.run_cmd("evidence", "echo proof")
        elif phase == "3-code":
            self.patch(path, rated, rated + "\n| M1 | the thing is done | 1 | 2 | Agent | "
                                            "Pass: see the evidence |")
            self.run_cmd("evidence", "echo proof")
        elif phase == "4-review":
            self.patch(path, "|---|---|---|---|---|\n\n## Final acceptance",
                       "|---|---|---|---|---|\n| M1 | Do the thing | Met | Met | — |\n\n"
                       "## Final acceptance")
            self.patch(path, "## Next steps\n", "## Next steps\n\nNothing left.\n")
            self.patch(path, rated, rated + "\n\nNone: review changed nothing.")

    def sign(self):
        self.commit()
        code, text = self.run_cmd("signoff")
        self.assertEqual(code, 0, text)
        return text

    def through(self, last):
        self.lite()
        for phase in ["1-scope", "2-design", "3-code", "4-review", "5-publish"]:
            self.enter(phase)
            if phase == last:
                return
            self.sign()

    def test_a_lite_build_runs_every_phase_and_gate(self):
        self.lite()
        text = self.enter("1-scope")
        self.assertIn("created %s" % self.doc("1-scope"), text)
        self.assertIn("gate: developer agrees the scope as a whole", text)
        self.assertIn("model: opus", text)
        text = self.sign()
        self.assertIn("next: europa phase 2-design", text)
        self.assertIn("claude --model opus", text)
        self.enter("2-design")
        self.assertIn("and the rating of every check", state.read(LITE_STATE)[0]["gate"])
        self.sign()
        text = self.enter("3-code")
        self.assertEqual(state.read(LITE_STATE)[0]["step"], "write")
        text = self.sign()
        self.assertIn("accepted:", text)
        self.assertIn("accepted", state.read(LITE_STATE)[0])
        self.enter("4-review")
        self.sign()
        self.enter("5-publish")
        text = self.sign()
        self.assertIn("tagged build/%s" % LITE, text)
        fm = state.read(LITE_STATE)[0]
        self.assertEqual(fm["signed_off"], ["1-scope", "2-design", "3-code", "4-review",
                                            "5-publish"])
        self.assertEqual(fm["next"], "build complete")
        self.assertIn("1-scope=t", fm["signed_off_by"])
        from europa_lib import model
        self.assertTrue(model.finished(fm))
        self.commit()
        code, text = self.run_cmd("check")
        self.assertEqual(code, 0, text)
        self.assertIn("build complete", self.run_cmd("status")[1])

    def test_each_phase_document_comes_from_the_lite_templates(self):
        self.through("5-publish")
        scope = self.read(self.doc("1-scope"))
        self.assertIn("# Build %s — Phase 1: Scope" % LITE, scope)
        self.assertIn("| # | Requirement | Accepted by |\n", scope, "no Agreed column")
        self.assertNotIn("Iteration plan", scope)
        self.assertNotIn("## Outcomes", scope)
        self.assertIn("| # | Check | Likelihood | Impact | Who |", self.read(self.doc("2-design")))
        for phase in ("3-code", "4-review", "5-publish"):
            self.assertIn("| # | Check | Likelihood | Impact | Who | Result |",
                          self.read(self.doc(phase)), phase)
        self.assertNotIn("## Feature plan", self.read(self.doc("2-design")))
        self.assertIn("Lite build · Phase 5 of 5: Publish", self.read(self.doc("5-publish")))

    def test_a_gate_cannot_be_skipped(self):
        self.lite()
        self.enter("1-scope")
        code, text = self.run_cmd("phase", "3-code")
        self.assertEqual(code, 1)
        self.assertIn("cannot enter 3-code: 1-scope, 2-design not signed off", text)
        self.assertIn("gate for 1-scope: developer agrees the scope as a whole", text)

    def test_a_lite_build_has_only_its_own_phases(self):
        self.lite()
        for name, says in (("1-requirements", "unknown phase '1-requirements'"),
                           ("iterating", "unknown phase 'iterating'")):
            code, text = self.run_cmd("phase", name)
            self.assertEqual(code, 1, name)
            self.assertIn(says, text)
            self.assertIn("Phases are: 1-scope, 2-design, 3-code, 4-review, 5-publish", text)
        code, text = self.run_cmd("phase", "2-design", "--iteration", "01")
        self.assertEqual(code, 1)
        self.assertIn("is a lite build: it has no iterations", text)

    def test_reopen_goes_back_as_in_an_old_build(self):
        self.through("4-review")
        code, text = self.run_cmd("phase", "3-code")
        self.assertEqual(code, 1)
        self.assertIn("pass --reopen", text)
        code, text = self.run_cmd("phase", "3-code", "--reopen")
        self.assertEqual(code, 0, text)
        self.assertIn("cleared accepted", text)
        fm = state.read(LITE_STATE)[0]
        self.assertEqual(fm["signed_off"], ["1-scope", "2-design"])
        self.assertEqual(fm["reopened"], ["3-code"])
        self.assertNotIn("accepted", fm)
        self.assertEqual(fm["step"], "write")

    def test_code_is_signed_off_against_a_clean_tree(self):
        self.through("3-code")
        self.commit()
        self.write("stray.txt", "x")
        code, text = self.run_cmd("signoff")
        self.assertEqual(code, 1)
        self.assertIn("working tree is not clean", text)

    def test_evidence_goes_into_the_lite_phase_document(self):
        self.through("2-design")
        self.run_cmd("evidence", "echo proof")
        self.assertIn("$ echo proof", self.read(self.doc("2-design")))

class TestLiteChecks(Base):
    """Lite builds, stage 3: what the documents say."""

    lite, doc, enter, sign, through, fill = (
        TestLitePhases.lite, TestLitePhases.doc, TestLitePhases.enter, TestLitePhases.sign,
        TestLitePhases.through, TestLitePhases.fill)
    RATED = "| # | Check | Likelihood | Impact | Who | Result |\n|---|---|---|---|---|---|"

    def check(self):
        return self.run_cmd("check", LITE)[1]

    def acceptance(self, row):
        """Replace 3-code.md's acceptance rows with one."""
        path = self.doc("3-code")
        text = self.read(path)
        start = text.index(self.RATED) + len(self.RATED)
        end = text.index("\n\n", start)
        self.write(path, text[:start] + "\n" + row + text[end:])

    def test_who_checks_follows_the_grid(self):
        from europa_lib.cmd_check import who_checks
        grid = {(l, i): who_checks(l, i) for l in (1, 2, 3) for i in (1, 2, 3)}
        self.assertEqual({k for k, v in grid.items() if v == "Agent"},
                         {(1, 1), (1, 2), (2, 1), (3, 1)})

    def test_scope_needs_a_must_and_no_wont_for_a_later_iteration(self):
        self.lite()
        self.run_cmd("phase", "1-scope")
        self.assertIn("C7  M1 has no requirement text", self.check())
        self.fill("1-scope")
        self.patch(self.doc("1-scope"), "| W1 | Export | Dropped |",
                   "| W1 | Export | Iteration 2 |")
        text = self.check()
        self.assertIn("W1 waits for a later iteration, but a lite build has none", text)
        self.assertIn("europa promote", text)
        self.assertNotIn("C22", text, "a lite scope is agreed as a whole")

    def test_design_plans_a_rated_check_for_every_must(self):
        self.through("2-design")
        self.assertNotIn("C31", self.check())
        path = self.doc("2-design")
        self.patch(path, "| M1 | the thing is done | 1 | 2 | Agent |",
                   "| M1 | the thing is done | 2 | 2 | Agent |")
        self.assertIn("Who is 'Agent', but likelihood 2 x impact 2 gives Developer", self.check())
        self.patch(path, "| 2 | 2 | Agent |", "| 4 | 1 | Agent |")
        self.assertIn("likelihood and impact are each 1, 2 or 3", self.check())
        self.patch(path, "| M1 | the thing is done | 4 | 1 | Agent |",
                   "| S1 | a should | 1 | 3 | Developer |")
        self.assertIn("C31  2-design.md Checks plans no check for M1", self.check())

    def test_code_needs_a_result_for_every_must(self):
        self.through("3-code")
        self.assertNotIn("C31", self.check())
        self.acceptance("| M1 | done | 1 | 2 | Agent | Awaiting the developer's report |")
        self.assertIn("3-code.md Acceptance M1 has no result yet", self.check())
        self.acceptance("| M1 | done | 1 | 2 | Agent | Pass |")
        self.assertIn("M1 is an agent check: quote its evidence", self.check())
        self.acceptance("| M1 | done | 3 | 3 | Developer | Not checked: risk accepted (score 9) |")
        self.assertIn("only an agent check can be a risk accepted", self.check())
        self.acceptance("| M1 | done | 1 | 2 | Agent | Not checked: risk accepted (score 3) |")
        self.assertIn("says score 3, but its score is 2", self.check())
        self.acceptance("| S1 | done | 1 | 1 | Agent | Pass: see the evidence |")
        self.assertIn("C17  M1 has no row in the acceptance table", self.check())

    def test_a_risk_accepted_is_named_at_the_gate(self):
        self.through("3-code")
        self.acceptance("| M1 | done | 1 | 2 | Agent | Not checked: risk accepted (score 2) |")
        self.assertNotIn("C31", self.check())
        self.assertIn("risk accepted, not checked: M1 (score 2)", self.sign())

    def test_final_acceptance_covers_what_review_changed(self):
        self.through("4-review")
        self.assertEqual(self.run_cmd("check", LITE)[0], 0, self.check())
        path = self.doc("4-review")
        self.patch(path, "|---|---|---|---|\n\n## Requirements met",
                   "|---|---|---|---|\n| Off by one | test | small | Fixed, test first |\n\n"
                   "## Requirements met")
        self.assertIn("review changed the build (Off by one) but Final acceptance has no row",
                      self.check())
        self.patch(path, "None: review changed nothing.",
                   "| R1 | the off-by-one fix | 2 | 2 | Developer | Seen right on screen |")
        self.assertNotIn("C20", self.check())
        self.patch(path, "| Developer | Seen right on screen |", "| Developer | pending |")
        self.assertIn("4-review.md Final acceptance R1 has no result yet", self.check())

    def test_review_without_a_change_says_so(self):
        self.through("4-review")
        self.patch(self.doc("4-review"), "None: review changed nothing.", "")
        self.assertIn('C20  Final acceptance has no rows: write "None: review changed nothing."',
                      self.check())

    def test_review_gives_every_requirement_a_verdict(self):
        self.through("4-review")
        path = self.doc("4-review")
        self.patch(path, "| M1 | Do the thing | Met | Met | — |",
                   "| M1 | Do the thing | Met | Awaiting | — |")
        self.assertIn("C24  M1 has no verdict for the build as reviewed", self.check())
        self.patch(path, "| M1 | Do the thing | Met | Awaiting | — |\n", "")
        self.assertIn("C24  M1 has no row in Requirements met", self.check())

    def test_anything_written_as_owed_is_owed(self):
        """Owed to publish is any text but a dash: "Waits for live data" is owed, not pending."""
        self.through("4-review")
        self.patch(self.doc("4-review"), "| Met | Met | — |", "| Met | Met | Waits for live data |")
        self.sign()
        self.enter("5-publish")
        self.assertIn("C25  review owes M1 to publish", self.check())

    def test_what_review_owes_publish_has_a_rated_delivery_row(self):
        self.through("4-review")
        self.patch(self.doc("4-review"), "| Met | Met | — |", "| Met | Met | Live load |")
        self.sign()
        self.enter("5-publish")
        self.assertIn("C25  review owes M1 to publish, but the", self.check())
        self.patch(self.doc("5-publish"), self.RATED,
                   self.RATED + "\n| M1 | loads live | 2 | 2 | Developer | Loads in 2s |")
        self.assertNotIn("C25", self.check())
        self.assertNotIn("C31", self.check())


class TestPromote(Base):
    """Lite builds, stage 5: promotion to a build made of iterations, during scope or design
    only, never back."""

    lite, doc, enter, sign, through, fill = (
        TestLitePhases.lite, TestLitePhases.doc, TestLitePhases.enter, TestLitePhases.sign,
        TestLitePhases.through, TestLitePhases.fill)
    ITER = LITE_DIR + "/01-thing"

    def promote(self, *args):
        code, text = self.run_cmd("promote", *args)
        self.assertEqual(code, 0, text)
        return text

    def test_promoting_in_design_moves_the_design_into_the_first_iteration(self):
        self.through("2-design")
        text = self.promote()
        self.assertIn("promoted %s to a build made of iterations (format 3)" % LITE, text)
        self.assertIn("moved 2-design.md to 01-thing/", text)
        self.assertFalse(os.path.exists(LITE_DIR + "/2-design.md"))
        self.assertTrue(os.path.exists(self.ITER + "/2-design.md"))
        fm = state.read(LITE_STATE)[0]
        self.assertEqual((fm["format"], fm["phase"], fm["iteration"], fm["signed_off"]),
                         ("3", "iterating", "01-thing", ["1-scope"]))
        self.assertNotIn("step", fm)
        ifm = state.read(self.ITER + "/0-iteration.md")[0]
        self.assertEqual((ifm["phase"], ifm["status"], ifm.get("takes", [])),
                         ("2-design", "in-progress", []))
        scope = self.read(LITE_DIR + "/1-scope.md")
        self.assertIn("| # | Requirement | Accepted by | Agreed |\n|---|---|---|---|\n"
                      "| M1 | Do the thing | demo | with the scope |", scope)
        self.assertIn("## Iteration plan", scope)
        self.assertIn("promoted to a build made of iterations", scope)
        for lite_prompt in ("agrees this scope as a whole", "A lite build", "no later iteration"):
            self.assertNotIn(lite_prompt, scope, "the lite template's prompts are untrue now")
        self.assertIn("Agreed: the date the developer agreed the row", scope)
        self.assertIn("moved here when the build was promoted", self.read(self.ITER + "/2-design.md"))
        self.assertIn("promoted from a lite build", self.read(LITE_STATE))
        self.assertNotIn("(lite)", self.run_cmd("status")[1])
        # what is left is the design's own work: what the iteration takes
        text = self.run_cmd("check")[1]
        self.assertIn("takes: lists no requirements", text)
        self.assertNotIn("C22", text, "the lite scope was agreed as a whole at its sign-off")
        fm, body = state.read(self.ITER + "/0-iteration.md")
        fm["takes"] = ["M1"]
        state.write(self.ITER + "/0-iteration.md", fm, body)
        self.assertEqual(self.run_cmd("check")[0], 0, self.run_cmd("check")[1])
        self.sign()
        code, text = self.run_cmd("phase", "3-code")
        self.assertEqual(code, 0, text)
        self.assertEqual(state.read(self.ITER + "/0-iteration.md")[0]["phase"], "3-code")

    def test_promoting_in_scope_asks_for_row_by_row_agreement(self):
        self.lite()
        self.enter("1-scope")
        text = self.promote()
        self.assertIn("Agreed column (proposed", text)
        self.assertEqual(os.listdir(LITE_DIR).count("01-thing"), 0, "no design to move yet")
        fm = state.read(LITE_STATE)[0]
        self.assertEqual((fm["format"], fm["phase"], fm["iteration"]), ("3", "1-scope", ""))
        self.assertIn("| M1 | Do the thing | demo | proposed |", self.read(LITE_DIR + "/1-scope.md"))
        self.assertIn("C22  M1 is not agreed by the developer yet", self.run_cmd("check")[1])

    def test_a_signed_off_design_is_approved_again_as_the_iteration_s(self):
        self.through("2-design")
        self.sign()
        text = self.promote("--slug", "first")
        self.assertIn("cleared the design's sign-off", text)
        self.assertTrue(os.path.exists(LITE_DIR + "/01-first/2-design.md"))
        self.assertEqual(state.read(LITE_DIR + "/01-first/0-iteration.md")[0]["signed_off"], [])

    def test_once_code_starts_the_build_stays_lite(self):
        self.through("3-code")
        code, text = self.run_cmd("promote")
        self.assertEqual(code, 1)
        self.assertIn("stays a lite build: promotion is only during scope and design", text)
        self.commit()
        self.run_cmd("phase", "2-design", "--reopen")
        code, text = self.run_cmd("promote")
        self.assertEqual(code, 1, "code started before the design was reopened")
        self.assertEqual(state.read(LITE_STATE)[0]["format"], "4")

    def test_only_a_lite_build_is_promoted(self):
        self.run_cmd("new", "other")
        code, text = self.run_cmd("promote")
        self.assertEqual(code, 1)
        self.assertIn("is not a lite build", text)


class TestSeveralBuilds(Base):
    """Stage 6 trial findings: with several builds in progress, a printed next command names the
    build, and evidence can be told which build it quotes into."""

    def two(self):
        self.run_cmd("new", "first", "--lite")
        code, text = self.run_cmd("new", "second", "--lite")
        self.assertEqual(code, 0, text)
        named = lambda slug: [b for b in os.listdir("docs/development") if b.endswith(slug)][0]
        return named(".first"), named(".second"), text

    def test_next_names_the_build_only_when_it_has_to(self):
        code, text = self.run_cmd("new", "only", "--lite")
        self.assertIn("next: europa phase 1-scope\n", text, "one build: the bare command works")
        first, second, text = self.two()
        self.assertIn("next: europa phase 1-scope %s" % second, text)
        code, text = self.run_cmd("phase", "1-scope", second)
        self.assertEqual(code, 0, text)
        self.write("docs/development/%s/1-scope.md" % second,
                   "# Scope\n\n" + LITE_SCOPE + "\n## Edit log\n\n- **2026-12-07** — written\n")
        code, text = self.run_cmd("signoff", second)
        self.assertEqual(code, 0, text)
        self.assertIn("next: europa phase 2-design %s" % second, text)

    def test_evidence_takes_the_build(self):
        first, second, _ = self.two()
        self.run_cmd("phase", "1-scope", second)
        code, text = self.run_cmd("evidence", "echo", "proof")
        self.assertEqual(code, 1)
        self.assertIn("europa evidence --build <build> <command>", text)
        code, text = self.run_cmd("evidence", "--build", second, "echo", "proof")
        self.assertEqual(code, 0, text)
        self.assertIn("$ echo proof", self.read("docs/development/%s/1-scope.md" % second))
        code, text = self.run_cmd("evidence", "--build", "nope", "echo", "proof")
        self.assertEqual(code, 1)
        self.assertIn("no build named nope", text)
        self.assertEqual(self.run_cmd("evidence", "--build")[0], 2)


class TestResolve(NestedFixtures):
    """`resolve` settles merge conflicts in europa's documents that need no judgement, leaves the
    rest marked, and never stages or commits."""

    SCOPE = NESTED_DIR + "/1-scope.md"

    def git(self, *argv, check=True):
        return subprocess.run(["git"] + list(argv), capture_output=True, text=True, check=check)

    def branches(self, mine, theirs):
        """A scoped build on main; `theirs` edits on branch other, `mine` on main, then main
        merges other. Each is a function that edits the working tree."""
        self.scoped()
        self.commit()
        self.git("checkout", "-q", "-b", "other")
        theirs()
        self.commit()
        self.git("checkout", "-q", "main")
        mine()
        self.commit()
        merged = self.git("merge", "-q", "other", check=False)
        self.assertNotEqual(merged.returncode, 0, "the merge was meant to conflict")

    def set_fm(self, key, value, path=NESTED_STATE):
        fm, body = state.read(path)
        fm[key] = value
        state.write(path, fm, body)

    def entry(self, date, text, path=SCOPE):
        self.patch(path, "## Edit log\n\n", "## Edit log\n\n- **%s** — %s\n" % (date, text))

    def add_entry(self, date, text, path=SCOPE):
        body = self.read(path)
        at = body.index("## Edit log")
        end = body.find("\n## ", at + 1)
        end = len(body) if end < 0 else end
        section = body[at:end].rstrip("\n") + "\n- **%s** — %s\n" % (date, text)
        self.write(path, body[:at] + section + ("\n" + body[end:].lstrip("\n") if end < len(body)
                                                 else ""))

    def unmerged_paths(self):
        return set(self.git("diff", "--name-only", "--diff-filter=U").stdout.split())

    def test_nothing_to_resolve(self):
        self.scoped()
        code, text = self.run_cmd("resolve")
        self.assertEqual(code, 0)
        self.assertIn("no merge conflicts", text)

    def test_logs_dates_and_the_index_need_no_judgement(self):
        def mine():
            self.add_entry("2026-12-09", "main's change")
            self.set_fm("updated", "2026-12-09")
            self.set_fm("title", "Mine")
            self.run_cmd("index")

        def theirs():
            self.add_entry("2026-12-08", "other's change\n  that wraps")
            self.set_fm("updated", "2026-12-08")
            self.set_fm("gate", "theirs")
            self.run_cmd("index")
        self.branches(mine, theirs)
        before = (self.head(), self.unmerged_paths())
        self.assertIn(self.SCOPE, before[1])
        code, text = self.run_cmd("resolve")
        self.assertEqual(code, 0, text)
        self.assertNotIn("left for the developer", text)
        scope = self.read(self.SCOPE)
        self.assertNotIn("<<<<<<<", scope)
        self.assertLess(scope.index("other's change\n  that wraps"), scope.index("main's change"),
                        "entries in date order, a wrapped entry kept whole")
        fm = self.build_fm()
        self.assertEqual(fm["updated"], "2026-12-09")
        self.assertEqual((fm["title"], fm["gate"]), ("Mine", "theirs"),
                         "keys changed on one side only both survive")
        self.assertIn("git add -- ", text)
        # it never stages and never commits
        self.assertEqual((self.head(), self.unmerged_paths()), before)
        self.git("add", "-A")
        self.assertEqual(self.run_cmd("check")[1].count("C32"), 0)

    def test_a_real_disagreement_is_left_marked_and_hand_work_is_never_overwritten(self):
        self.branches(lambda: self.set_fm("next", "mine"), lambda: self.set_fm("next", "theirs"))
        code, text = self.run_cmd("resolve")
        self.assertEqual(code, 0, text)
        self.assertIn("left for the developer", text)
        self.assertIn("front matter: next", text)
        state_text = self.read(NESTED_STATE)
        self.assertIn("<<<<<<< ours\nnext: mine\n=======\nnext: theirs\n>>>>>>> theirs\n",
                      state_text)
        self.assertEqual(state_text.count("<<<<<<<"), 1, "only the key in dispute is marked")
        code, text = self.run_cmd("check")
        self.assertIn("C32", text)
        # the developer half-settles it by hand; resolve leaves that alone
        self.write(NESTED_STATE, state_text.replace("next: theirs", "next: decided"))
        text = self.run_cmd("resolve")[1]
        self.assertIn("edited since the merge", text)
        self.assertIn("next: decided", self.read(NESTED_STATE))
        # and once no markers remain, it counts as resolved by hand
        fixed = re.sub(r"<<<<<<< ours\n.*?>>>>>>> theirs\n", "next: decided\n",
                       self.read(NESTED_STATE), flags=re.S)
        self.write(NESTED_STATE, fixed)
        text = self.run_cmd("resolve")[1]
        self.assertIn("resolved by hand", text)
        self.assertIn("git add -- ", text)

    def test_brief_facts_merge_row_by_row(self):
        def mine():
            self.patch("docs/project.md", "| lint | — |", "| lint | ruff |")
        def theirs():
            self.patch("docs/project.md", "| build | — |", "| build | make |")
        self.branches(mine, theirs)
        self.assertIn("docs/project.md", self.unmerged_paths())
        text = self.run_cmd("resolve")[1]
        brief = self.read("docs/project.md")
        self.assertNotIn("<<<<<<<", brief, text)
        self.assertIn("| lint | ruff |", brief)
        self.assertIn("| build | make |", brief)

    def test_code_is_listed_not_touched(self):
        def mine():
            self.write("app.py", "mine\n")
        def theirs():
            self.write("app.py", "theirs\n")
        self.write("app.py", "base\n")
        self.branches(mine, theirs)
        before = self.read("app.py")
        text = self.run_cmd("resolve")[1]
        self.assertIn("not europa's documents", text)
        self.assertIn("app.py", text)
        self.assertEqual(self.read("app.py"), before)

    def test_two_iterations_with_one_number_are_caught(self):
        import shutil
        self.scoped()
        self.run_cmd("iteration", "new", "first")
        shutil.copytree(ITER1, NESTED_DIR + "/01-other")
        text = self.run_cmd("check")[1]
        self.assertIn("01-first and 01-other share the number 01", text)

    def test_the_hook_waits_while_a_merge_is_under_way(self):
        from europa_lib import cmd_check
        self.branches(lambda: self.set_fm("next", "mine"), lambda: self.set_fm("next", "theirs"))
        self.assertEqual(cmd_check.gate(layout.repo_root(), "t"), [])


class TestSuggestIteration(NestedFixtures):
    def test_an_iterations_documents_are_listed_like_any_file(self):
        self.scoped()
        self.commit()
        self.run_cmd("iteration", "new", "first")
        self.commit()
        self.patch(ITER1 + "/2-design.md", "## Edit log\n", "## Edit log\n\n- **2026-12-07** — x\n")
        text = self.run_cmd("git")[1]
        self.assertIn("modified       %s/2-design.md" % ITER1, text)
        self.assertNotIn("keep out", text)


class TestStandards(NestedFixtures):
    def test_a_full_build_applies_the_standards_until_the_developer_opts_out(self):
        self.run_cmd("new", "thing")
        self.assertEqual(state.read(NESTED_STATE)[0]["standards"], "on")
        fm, body = state.read(NESTED_STATE)
        fm["standards"] = "off"
        state.write(NESTED_STATE, fm, body)
        self.assertEqual(self.run_cmd("check")[0], 0, "an opted-out build is still valid")


class TestStandardsCandidates(NestedFixtures):
    def test_candidate_groups_in_a_design_are_quoted_for_the_next_scope(self):
        self.scoped()
        self.commit()
        self.run_cmd("iteration", "new", "first")
        self.patch(ITER1 + "/2-design.md", "| Group | Kind | Places | Decision |\n|---|---|---|---|\n",
                   "| Group | Kind | Places | Decision |\n|---|---|---|---|\n"
                   "| Strategy | Missing | 3 | candidate |\n"
                   "| Dependency injection | Standard | 4 | agreed |\n")
        text = self.run_cmd("candidates", NESTED)[1]
        self.assertIn("code-standards groups left as candidates", text)
        self.assertIn("Strategy (Missing, 3 places), in %s/2-design.md" % ITER1, text)
        self.assertNotIn("Dependency injection", text, "an agreed group is built, not offered")


class TestResolveMerge(unittest.TestCase):
    """The section merge itself, on texts."""

    def merge(self, ours, base, theirs):
        from europa_lib import cmd_resolve
        return cmd_resolve.merge_document(ours, base, theirs)

    def test_evidence_from_both_sides_is_kept_whole(self):
        base = "# D\n\n## Evidence\n\n```console\n$ a\n```\n"
        ours = base + "\n```console\n$ b\n```\n"
        theirs = base + "\n```console\n$ c\n```\n"
        text, notes, open_ = self.merge(ours, base, theirs)
        self.assertEqual(open_, [])
        self.assertEqual(text.count("```"), 6)
        self.assertLess(text.index("$ b"), text.index("$ c"))

    def test_rows_in_several_tables_of_one_section(self):
        base = ("## Requirements\n\n### Must\n\n| # | R |\n|---|---|\n| M1 | a |\n| M2 | b |\n\n"
                "### Should\n\n| # | R |\n|---|---|\n| S1 | c |\n")
        ours = base.replace("| M1 | a |", "| M1 | a2 |")
        theirs = base.replace("| M2 | b |", "| M2 | b2 |\n| M3 | new |")
        text, _, open_ = self.merge(ours, base, theirs)
        self.assertEqual(open_, [])
        self.assertIn("| M1 | a2 |\n| M2 | b2 |\n| M3 | new |\n", text)

    def test_the_same_row_changed_both_ways_is_left(self):
        base = "## Facts\n\n| Fact | Value |\n|---|---|\n| test | — |\n"
        text, _, open_ = self.merge(base.replace("—", "a"), base, base.replace("—", "b"))
        self.assertEqual(open_, ["## Facts: test"], "the row in dispute is named")
        self.assertIn("<<<<<<< ours", text)

    def test_the_gate_keys_are_one_decision(self):
        base = "---\nphase: 2-design\nstatus: in-progress\nsigned_off: 1-scope\nnext: a\n---\n# B\n"
        ours = base.replace("status: in-progress", "status: awaiting-signoff")
        theirs = base.replace("signed_off: 1-scope", "signed_off: 1-scope, 2-design")
        text, _, open_ = self.merge(ours, base, theirs)
        self.assertEqual(open_, ["front matter: phase, status, signed_off (one decision)"])
        self.assertIn("<<<<<<< ours\nphase: 2-design\nstatus: awaiting-signoff\n"
                      "signed_off: 1-scope\n=======\nphase: 2-design\nstatus: in-progress\n"
                      "signed_off: 1-scope, 2-design\n>>>>>>> theirs\n", text)
        # one side changing the gate and the other only next: both kept
        theirs = base.replace("next: a", "next: b")
        text, _, open_ = self.merge(ours, base, theirs)
        self.assertEqual(open_, [])
        self.assertIn("status: awaiting-signoff\nsigned_off: 1-scope\nnext: b\n", text)

    def test_generated_regions_never_conflict(self):
        base = "# I\n\n<!-- europa:index -->\nold\n<!-- /europa:index -->\n\nprose\n"
        text, notes, open_ = self.merge(base.replace("old", "mine"), base,
                                        base.replace("old", "theirs"))
        self.assertEqual(open_, [])
        self.assertIn("mine", text)
        self.assertIn("generated regions: europa index rewrites them", notes)


class TestHistory(Base):
    """history: earlier builds that changed a path or wrote about a word, for a new build to read
    before it proposes anything."""

    def build(self, slug):
        self.run_cmd("new", slug, "--lite", "--title", slug.capitalize())
        return [b for b in os.listdir("docs/development") if b.endswith("." + slug)][0]

    def code(self, path, text="x"):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        self.write(path, text)
        self.commit()

    def accept(self, build):
        path = "docs/development/%s/0-build.md" % build
        fm, body = state.read(path)
        fm["accepted"] = self.head()
        state.write(path, fm, body)
        self.commit()

    def test_a_path_finds_the_build_that_changed_it_up_to_its_accepted_commit(self):
        registers = self.build("registers")
        self.commit()
        self.code("App/Registers/Marks.cs")
        self.accept(registers)
        self.code("App/Registers/Later.cs")
        code, text = self.run_cmd("history", "App/Registers", "--build", "none")
        self.assertEqual(code, 0, text)
        self.assertIn("docs/development/%s/  in progress, 1-scope: Registers" % registers, text)
        self.assertIn("changed  App/Registers/Marks.cs\n", text)
        self.assertNotIn("Later.cs", text, "a change after the accepted commit is not the build's")

    def test_an_unaccepted_build_ends_at_the_last_commit_of_its_folder(self):
        marks = self.build("marks")
        self.commit()
        self.code("App/Marks.cs")
        self.code("docs/development/%s/3-code.md" % marks, "# Code\n")
        self.code("App/Unrelated.cs")
        text = self.run_cmd("history", "App/", "--build", "none")[1]
        self.assertIn("changed  App/Marks.cs", text)
        self.assertNotIn("Unrelated.cs", text)

    def test_a_word_finds_documents_that_name_it_but_not_generated_or_commented_text(self):
        first = self.build("first")
        second = self.build("second")
        self.write("docs/development/%s/2-design.md" % first,
                   "# Design\n\n<!-- europa:nav -->\nWaitlist link\n<!-- /europa:nav -->\n"
                   "<!-- the Waitlist prompt -->\nThe waitlist keeps order.\nWAITLIST again.\n")
        self.write("docs/development/%s/2-design.md" % second,
                   "# Design\n\n<!-- pipeline:nav -->\nwaitlist\n<!-- /pipeline:nav -->\n")
        self.commit()
        text = self.run_cmd("history", "waitlist", "--build", "none")[1]
        self.assertIn("read     2-design.md (2)", text, "case ignored, nav and comments not")
        self.assertNotIn(second, text)

    def test_a_file_is_searched_for_in_documents_by_its_name(self):
        first = self.build("first")
        self.write("docs/development/%s/3-code.md" % first, "# Code\n\nSee `Marks.cs`.\n")
        self.commit()
        text = self.run_cmd("history", "App/Registers/Marks.cs", "--build", "none")[1]
        self.assertIn("read     3-code.md (1)", text)

    def test_the_build_asking_is_left_out_and_builds_come_newest_first(self):
        old = self.build("old")
        new = self.build("new")
        asking = self.build("asking")
        for build in (old, new, asking):
            self.code("docs/development/%s/1-scope.md" % build, "# Scope\n\nExports.\n")
        text = self.run_cmd("history", "exports", "--build", asking)[1]
        self.assertIn("(leaving out %s)" % asking, text)
        self.assertNotIn("docs/development/%s/" % asking, text)
        self.assertLess(text.index(new), text.index(old))

    def test_nothing_found_and_no_terms(self):
        self.build("only")
        self.assertIn("no earlier build changed a file or wrote a document matching: zebra",
                      self.run_cmd("history", "zebra")[1])
        self.assertEqual(self.run_cmd("history")[0], 2)


class TestUpdate(Base):
    """A bare repository stands in for the upstream, `seed` for whoever publishes to it and
    `europa` for the checkout being checked. No network: the remote is a local path. The cwd
    is the Base project repository, so a check that read the cwd would report on it."""

    def setUp(self):
        super().setUp()
        from europa_lib import cmd_update
        self.cmd_update = cmd_update
        self.default = cmd_update.CHECKOUT_FROM
        self.addCleanup(setattr, cmd_update, "CHECKOUT_FROM", self.default)
        self.place = tempfile.mkdtemp()
        self.upstream = os.path.join(self.place, "up.git")
        self.seed = os.path.join(self.place, "seed")
        self.europa = os.path.realpath(os.path.join(self.place, "europa"))
        subprocess.run(["git", "init", "-q", "--bare", "-b", "main", self.upstream], check=True)
        self.clone(self.seed)
        self.publish("SKILL.md", "first")
        self.clone(self.europa)
        cmd_update.CHECKOUT_FROM = self.europa

    def git(self, where, *argv):
        return subprocess.run(["git", "-C", where] + list(argv), capture_output=True, text=True,
                              check=True).stdout

    def clone(self, where):
        subprocess.run(["git", "clone", "-q", self.upstream, where], check=True,
                       capture_output=True)
        for key, value in (("user.email", "t@t"), ("user.name", "t")):
            self.git(where, "config", key, value)

    def commit(self, where, name, subject):
        with open(os.path.join(where, name), "a", encoding="utf-8") as fh:
            fh.write(subject + "\n")
        self.git(where, "add", "-A")
        self.git(where, "commit", "-qm", subject)

    def publish(self, name, subject):
        self.commit(self.seed, name, subject)
        self.git(self.seed, "push", "-q", "origin", "main")

    def checkout_state(self):
        return (self.git(self.europa, "rev-parse", "HEAD"),
                self.git(self.europa, "status", "--porcelain"))

    def test_the_default_is_europas_own_folder(self):
        self.assertEqual(self.default, os.path.dirname(os.path.realpath(self.cmd_update.__file__)))
        self.assertTrue(os.path.isfile(os.path.join(self.default, "..", "..", "SKILL.md")))

    def test_up_to_date(self):
        code, text = self.run_cmd("update", "--check")
        self.assertEqual(code, 0)
        head = self.git(self.europa, "rev-parse", "--short", "HEAD").strip()
        self.assertEqual(text.strip(), "europa is up to date (%s)" % head)

    def test_behind_with_a_clean_tree_offers_the_pull_and_never_pulls(self):
        self.publish("SKILL.md", "Add the second thing")
        self.publish("README.md", "Add the third thing")
        before = self.checkout_state()
        code, text = self.run_cmd("update", "--check")
        self.assertEqual(code, 0)
        self.assertIn("europa is 2 commits behind origin/main", text)
        self.assertIn("Add the second thing", text)
        self.assertIn("Add the third thing", text)
        self.assertIn("safe to fast-forward", text)
        self.assertIn("git -C %s pull --ff-only" % self.europa, text)
        self.assertEqual(self.checkout_state(), before)

    def test_without_check_it_checks_and_a_wrong_flag_is_refused(self):
        self.publish("SKILL.md", "second")
        self.assertEqual(self.run_cmd("update")[1], self.run_cmd("update", "--check")[1])
        code, text = self.run_cmd("update", "--pull")
        self.assertEqual(code, 2)
        self.assertIn("usage: europa update [--check]", text)

    def test_behind_with_local_changes_offers_no_pull(self):
        self.publish("SKILL.md", "second")
        for name in ("SKILL.md", "notes.md"):
            with open(os.path.join(self.europa, name), "a", encoding="utf-8") as fh:
                fh.write("edited\n")
        before = self.checkout_state()
        code, text = self.run_cmd("update", "--check")
        self.assertEqual(code, 0)
        self.assertIn("europa is 1 commit behind origin/main", text)
        self.assertIn("second", text)
        self.assertIn("no pull offered until these local changes are committed or set aside", text)
        self.assertIn("SKILL.md", text)
        self.assertIn("notes.md", text)
        self.assertNotIn("pull --ff-only", text)
        self.assertEqual(self.checkout_state(), before)

    def test_ahead_offers_no_pull(self):
        self.commit(self.europa, "SKILL.md", "mine")
        code, text = self.run_cmd("update", "--check")
        self.assertEqual(code, 0)
        self.assertIn("europa is 1 commit ahead of origin/main", text)
        self.assertIn("no pull offered", text)
        self.assertNotIn("pull --ff-only", text)

    def test_diverged_offers_no_pull(self):
        self.commit(self.europa, "notes.md", "mine")
        self.publish("SKILL.md", "theirs")
        before = self.checkout_state()
        code, text = self.run_cmd("update", "--check")
        self.assertEqual(code, 0)
        self.assertIn("diverged from origin/main: 1 commit ahead and 1 commit behind", text)
        self.assertIn("theirs", text)
        self.assertIn("no pull offered", text)
        self.assertNotIn("pull --ff-only", text)
        self.assertEqual(self.checkout_state(), before)

    def test_no_upstream_is_one_line(self):
        self.git(self.europa, "branch", "--unset-upstream")
        code, text = self.run_cmd("update", "--check")
        self.assertEqual(code, 0)
        self.assertEqual(text.strip().count("\n"), 0)
        self.assertIn("no upstream branch", text)
        self.assertIn("carrying on", text)

    def test_an_unreachable_upstream_is_one_line(self):
        self.git(self.europa, "remote", "set-url", "origin", os.path.join(self.place, "gone.git"))
        code, text = self.run_cmd("update", "--check")
        self.assertEqual(code, 0)
        self.assertEqual(text.strip().count("\n"), 0)
        self.assertIn("could not reach the upstream", text)

    def test_a_remote_that_never_answers_is_cut_off(self):
        slow = os.path.join(self.place, "slow-ssh")
        self.write(slow, "#!/bin/sh\nsleep 10\n")
        os.chmod(slow, 0o755)
        previous = os.environ.get("GIT_SSH_COMMAND")
        os.environ["GIT_SSH_COMMAND"] = slow
        self.addCleanup(lambda: os.environ.pop("GIT_SSH_COMMAND", None) if previous is None
                        else os.environ.__setitem__("GIT_SSH_COMMAND", previous))
        self.addCleanup(setattr, self.cmd_update, "FETCH_SECONDS", self.cmd_update.FETCH_SECONDS)
        self.cmd_update.FETCH_SECONDS = 1
        self.git(self.europa, "remote", "set-url", "origin", "ssh://example.invalid/x")
        started = datetime.datetime.now()
        code, text = self.run_cmd("update", "--check")
        self.assertLess((datetime.datetime.now() - started).total_seconds(), 5)
        self.assertEqual(code, 0)
        self.assertEqual(text.strip().count("\n"), 0)
        self.assertIn("no answer in 1 s", text)

    def test_not_a_checkout_is_one_line(self):
        self.cmd_update.CHECKOUT_FROM = tempfile.mkdtemp()
        code, text = self.run_cmd("update", "--check")
        self.assertEqual(code, 0)
        self.assertEqual(text.strip().count("\n"), 0)
        self.assertIn("not a git checkout", text)

    def test_a_copy_inside_another_repository_is_not_checked(self):
        self.cmd_update.CHECKOUT_FROM = self.tmp
        code, text = self.run_cmd("update", "--check")
        self.assertEqual(code, 0)
        self.assertIn("not a git checkout of its own", text)

    def test_git_missing_is_one_line(self):
        path = os.environ.get("PATH", "")
        self.addCleanup(os.environ.__setitem__, "PATH", path)
        os.environ["PATH"] = tempfile.mkdtemp()
        code, text = self.run_cmd("update", "--check")
        self.assertEqual(code, 0)
        self.assertEqual(text.strip().count("\n"), 0)
        self.assertIn("carrying on", text)


if __name__ == "__main__":
    unittest.main()
