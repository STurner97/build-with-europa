"""Tests for the dispatcher. Run: python3 -m unittest discover -s scripts/tests

Each test builds a throwaway git repo, so nothing here touches a real project. The repo has a
`main` branch that goes live, and the work happens on a branch `feat`, as it does in a team.
"""

import io
import json
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)

from pipeline_lib import cli, cmd_check, gitread, layout, model, state, versions  # noqa: E402

V = "feat"
BUILD = "feat/01-thing"
B = "docs/development/feat/01-thing"
VERSION = "docs/development/feat/version.md"
STATE = B + "/0-build.md"
REQS = B + "/1-requirements.md"
DESIGN = B + "/2-design.md"
DEV = B + "/3-development.md"
REVIEW = B + "/4-review.md"
GATE_SCRIPT = os.path.join(os.path.dirname(HERE), "hooks", "gate.py")


def git(*argv):
    return subprocess.run(["git"] + list(argv), capture_output=True, text=True,
                          check=True).stdout.strip()


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(self._cleanup)
        self.prev = os.getcwd()
        os.chdir(self.tmp)
        git("init", "-q", "-b", "main", ".")
        for key, value in (("user.email", "t@t"), ("user.name", "t")):
            git("config", key, value)
        os.makedirs("docs", exist_ok=True)
        self.write("docs/project.md", "# P\n\n| Fact | Value |\n|---|---|\n| test | python3 |\n"
                   "| delivery | deploy |\n| main | main |\n| merge | merge |\n")
        self.commit("start")
        git("switch", "-q", "-c", "feat")

    def _cleanup(self):
        os.chdir(self.prev)

    def run_cmd(self, *argv):
        """Returns (exit code, stdout+stderr)."""
        out = io.StringIO()
        err = io.StringIO()
        code = cli.main(list(argv), cli.Out(out, err))
        return code, out.getvalue() + err.getvalue()

    def ok(self, *argv):
        code, text = self.run_cmd(*argv)
        self.assertEqual(code, 0, "pipeline %s:\n%s" % (" ".join(argv), text))
        return text

    def read(self, path):
        with open(path, encoding="utf-8") as fh:
            return fh.read()

    def write(self, path, text):
        os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(text)

    def patch(self, path, old, new):
        text = self.read(path)
        self.assertIn(old, text, "patch target missing in %s" % path)
        self.write(path, text.replace(old, new, 1))

    def set(self, path, **values):
        fm, body = state.read(path)
        fm.update(values)
        state.write(path, fm, body)

    def commit(self, message="wip"):
        git("add", "-A")
        subprocess.run(["git", "commit", "-qm", message, "--allow-empty"], check=True)

    def head(self):
        return git("rev-parse", "HEAD")

    def log(self, path):
        """An edit-log entry, which every document needs before sign-off (C19)."""
        self.patch(path, "## Edit log\n", "## Edit log\n\n- **2026-10-08** — written\n")

    # ---- a build, phase by phase

    def start(self, name="thing"):
        self.ok("version", "new", V)
        self.ok("new", name)

    def good_requirements(self, path=REQS):
        self.patch(path, "| M1 |  |  | proposed |",
                   "| M1 | Do the thing | `make demo` | 2026-10-08 |")
        self.patch(path, "| # | Deferred | Where it goes |\n|---|---|---|",
                   "| # | Deferred | Where it goes |\n|---|---|---|\n| W1 | Other | Build 02 |")

    def through_requirements(self):
        self.start()
        self.ok("phase", "1-requirements")
        self.good_requirements()
        self.log(REQS)
        return self.ok("signoff")

    def through_design(self):
        self.through_requirements()
        self.ok("phase", "2-design")
        self.patch(DESIGN, "| # | Satisfied by |\n|---|---|",
                   "| # | Satisfied by |\n|---|---|\n| M1 | The thing doer |")
        self.ok("evidence", "echo proof")
        self.log(DESIGN)
        return self.ok("signoff")

    def accept(self, rid="M1", verdict="Pass", path=DEV):
        self.patch(path, "| # | Requirement | Demonstrated by | Verdict |\n|---|---|---|---|",
                   "| # | Requirement | Demonstrated by | Verdict |\n|---|---|---|---|\n"
                   "| %s | Do the thing | `make demo` | %s |" % (rid, verdict))

    def through_development(self):
        self.through_design()
        self.ok("phase", "3-development")
        self.accept()
        self.log(DEV)
        return self.ok("signoff")

    def review(self, owed="—", verdict="Pass"):
        self.ok("phase", "4-review")
        header = ("| # | Requirement | At development | Now | Owed to go-live |\n"
                  "|---|---|---|---|---|")
        self.patch(REVIEW, header, header + "\n| M1 | Do the thing | Pass | Pass | %s |" % owed)
        self.patch(REVIEW, "| # | Check | How | Result |\n|---|---|---|---|",
                   "| # | Check | How | Result |\n|---|---|---|---|\n"
                   "| F1 | It still starts | `make demo` | %s |" % verdict)
        self.patch(REVIEW, "## Next steps\n", "## Next steps\n\n- Publish the version.\n")
        self.log(REVIEW)

    def through_review(self, owed="—"):
        self.through_development()
        self.review(owed)
        self.commit()
        return self.ok("signoff")

    # ---- the version

    def prepare_publish(self, live_rows="| 01/M1 | Do the thing live | open the page | "
                                        "waits for go-live |"):
        self.ok("phase", "publish")
        self.patch(VERSION, "| # | Feature | Status |\n|---|---|---|",
                   "| # | Feature | Status |\n|---|---|---|\n| V1 | The thing | done |")
        self.patch(VERSION, "## Go-live checklist\n", "## Go-live checklist\n\n1. Merge.\n")
        self.patch(VERSION, "## Release notes\n", "## Release notes\n\nYou can do the thing.\n")
        self.patch(VERSION, "## Rolling back\n", "## Rolling back\n\nRedeploy the last commit.\n")
        self.patch(VERSION, "| # | Check | What to do and look for | Result |\n|---|---|---|---|",
                   "| # | Check | What to do and look for | Result |\n|---|---|---|---|\n"
                   + live_rows)
        self.log(VERSION)

    def approve(self):
        self.through_review(owed="live page")
        self.prepare_publish()
        self.commit()
        return self.ok("signoff", V)

    def merge_approval(self):
        """The developer commits the approval and merges that commit into main."""
        self.commit("approval")
        target = self.head()
        git("switch", "-q", "main")
        git("merge", "-q", "--no-ff", "-m", "merge feat", target)
        merged = self.head()
        git("switch", "-q", "feat")
        return target, merged

    def record_live(self):
        self.patch(VERSION, "| waits for go-live |", "| Pass |")
        self.patch(VERSION, "## What went live\n",
                   "## What went live\n\nmain at the merge, by the developer.\n")


# ======================================================================== versions

class TestVersionNew(Base):
    def test_creates_the_version_on_this_branch(self):
        text = self.ok("version", "new", V)
        fm, _ = state.read(VERSION)
        self.assertEqual((fm["version"], fm["branch"], fm["type"], fm["step"]),
                         (V, "feat", "standard", "build"))
        self.assertIn("created %s" % VERSION, text)
        self.assertIn("/pipeline-requirements", text)

    def test_one_in_progress_version_per_branch(self):
        self.ok("version", "new", V)
        code, text = self.run_cmd("version", "new", "another")
        self.assertEqual(code, 1)
        self.assertIn("C27", text)

    def test_an_approved_version_makes_room_for_the_next(self):
        self.approve()
        self.commit()
        self.ok("version", "new", "feat-two")
        self.assertEqual(layout.open_versions(layout.repo_root(), "feat"), ["feat-two"])

    def test_a_name_used_on_another_branch_is_refused(self):
        git("switch", "-q", "-c", "other")
        self.ok("version", "new", "shared-name")
        self.commit()
        git("switch", "-q", "feat")
        code, text = self.run_cmd("version", "new", "shared-name")
        self.assertEqual(code, 1)
        self.assertIn("branch other already has", text)

    def test_a_tagged_name_is_refused(self):
        git("tag", "vold")
        code, text = self.run_cmd("version", "new", "old")
        self.assertEqual(code, 1)
        self.assertIn("already tagged", text)

    def test_names_are_lowercase_hyphenated(self):
        self.assertEqual(self.run_cmd("version", "new", "Bad_Name")[0], 1)

    def test_small_version_uses_its_own_template(self):
        self.ok("version", "new", V, "--small")
        fm, body = state.read(VERSION)
        self.assertEqual(fm["type"], "small")
        self.assertIn("## User acceptance testing", body)


class TestVersionRename(Base):
    def test_moves_the_folder_and_keeps_the_builds(self):
        self.start()
        text = self.ok("version", "rename", "college-insights")
        self.assertIn("renamed version feat -> college-insights", text)
        path = "docs/development/college-insights/version.md"
        self.assertEqual(state.read(path)[0]["version"], "college-insights")
        self.assertIn("# Version college-insights", self.read(path))
        self.assertTrue(os.path.exists("docs/development/college-insights/01-thing/0-build.md"))
        root = layout.repo_root()
        for target in ("college-insights", "college-insights/01-thing"):
            self.assertEqual(cmd_check.bookkeeping_only(cmd_check.validate_any(root, target)), [])

    def test_a_live_version_keeps_its_name(self):
        self.set_live()
        code, text = self.run_cmd("version", "rename", "other", V)
        self.assertEqual(code, 1)
        self.assertIn("keeps its name", text)

    def set_live(self):
        self.ok("version", "new", V)
        self.set(VERSION, signed_off=["publish", "live"])


# ======================================================================== builds

class TestNew(Base):
    def test_builds_are_numbered_within_the_version(self):
        self.start()
        self.set(STATE, signed_off=list(model.PHASES), phase="4-review", status="signed-off")
        text = self.ok("new", "second")
        self.assertIn("feat/02-second", text)
        self.assertTrue(os.path.exists("docs/development/feat/02-second/0-build.md"))

    def test_needs_a_version(self):
        code, text = self.run_cmd("new", "thing")
        self.assertEqual(code, 1)
        self.assertIn("pipeline version new", text)

    def test_a_small_version_has_no_builds(self):
        self.ok("version", "new", V, "--small")
        code, text = self.run_cmd("new", "thing")
        self.assertEqual(code, 1)
        self.assertIn("small", text)

    def test_is_idempotent(self):
        self.start()
        text = self.ok("new", "thing")
        self.assertIn("already there", text)
        self.assertFalse(os.path.exists("docs/development/feat/02-thing"))

    def test_lists_the_build_in_the_version_document(self):
        self.start()
        self.assertIn("[Thing](01-thing/0-build.md)", self.read(VERSION))


class TestPhase(Base):
    def test_refuses_unsigned_predecessor(self):
        self.start()
        self.ok("phase", "1-requirements")
        code, text = self.run_cmd("phase", "2-design")
        self.assertEqual(code, 1)
        self.assertIn("1-requirements not signed off", text)

    def test_force_records_the_shortcut(self):
        self.start()
        self.ok("phase", "2-design", "--force")
        self.assertEqual(state.read(STATE)[0]["forced"], ["2-design"])

    def test_refuses_while_blocked(self):
        self.start()
        self.set(STATE, status="blocked", blocked_on=["O1"])
        self.assertEqual(self.run_cmd("phase", "1-requirements")[0], 1)

    def test_release_and_old_publish_names_are_refused(self):
        self.start()
        self.assertIn("out of scope", self.run_cmd("phase", "4-release")[1])
        self.assertIn("the version's", self.run_cmd("phase", "5-publish")[1])

    def test_reopen_unsigns_and_clears_accepted(self):
        self.through_review()
        self.assertIn("accepted", state.read(STATE)[0])
        self.ok("phase", "3-development", "--reopen")
        fm, _ = state.read(STATE)
        self.assertNotIn("accepted", fm)
        self.assertEqual(fm["signed_off"], ["1-requirements", "2-design"])

    def test_nav_links_the_version(self):
        self.through_requirements()
        self.assertIn("[Version feat](../version.md)", self.read(REQS))
        self.assertIn("[State](0-build.md)", self.read(REQS))

    def test_names_the_model_and_the_paths_it_wrote(self):
        self.ok("version", "new", V)
        text = self.ok("new", "thing")
        self.assertIn("created %s" % STATE, text)
        self.assertIn("created %s" % REQS, text, "a build starts with its requirements document")
        self.through_requirements_signed()
        text = self.ok("phase", "2-design")
        self.assertIn("created %s" % DESIGN, text)
        self.assertIn("updated %s" % STATE, text)
        self.assertIn("model: opus", text)

    def through_requirements_signed(self):
        self.good_requirements()
        self.log(REQS)
        self.ok("signoff")


# ======================================================================== checks

class TestCheck(Base):
    def codes(self, target=BUILD):
        return [c for c, _ in cmd_check.validate_any(layout.repo_root(), target)]

    def test_a_well_formed_build_passes(self):
        self.through_review()
        self.ok("check")

    def test_requirements_need_a_must_and_a_wont(self):
        self.start()
        self.ok("phase", "1-requirements")
        codes = self.codes()
        self.assertIn("C7", codes)
        self.assertIn("C8", codes)

    def test_a_proposed_row_is_not_agreed(self):
        self.start()
        self.ok("phase", "1-requirements")
        self.good_requirements()
        self.patch(REQS, "| 2026-10-08 |", "| proposed |")
        self.assertIn("C22", self.codes())

    def test_design_needs_evidence_and_every_must(self):
        self.through_requirements()
        self.ok("phase", "2-design")
        codes = self.codes()
        self.assertIn("C9", codes)
        self.assertIn("C10", codes)

    def test_development_needs_a_uat_verdict_per_must(self):
        self.through_design()
        self.ok("phase", "3-development")
        self.assertIn("C17", self.codes())
        self.accept(verdict="pending")
        self.assertIn("C17", self.codes())

    def test_review_needs_final_acceptance_next_steps_and_requirements_met(self):
        self.through_development()
        self.ok("phase", "4-review")
        codes = self.codes()
        self.assertIn("C20", codes)
        self.assertIn("C24", codes)

    def test_links_in_code_are_ignored_and_broken_links_are_named(self):
        self.through_requirements()
        self.patch(REQS, "## Edit log\n", "## Edit log\n\n`[x](nowhere.md)`\n[y](gone.md)\n")
        problems = cmd_check.validate(layout.repo_root(), BUILD)
        self.assertEqual([m for c, m in problems if c == "C15"],
                         ["1-requirements.md links to gone.md, which does not exist"])

    def test_an_older_format_is_named(self):
        self.start()
        self.set(STATE, format="2")
        self.assertIn("C1", self.codes())

    def test_a_newer_format_is_left_alone(self):
        self.start()
        self.set(STATE, format="9", phase="9-unknown")
        self.assertEqual(self.codes(), ["C33"])

    def test_unfinished_documents_are_not_bookkeeping(self):
        self.start()
        self.ok("phase", "1-requirements")
        problems = cmd_check.validate(layout.repo_root(), BUILD)
        self.assertTrue(problems)
        self.assertEqual(cmd_check.bookkeeping_only(problems), [])

    def test_drift_is_bookkeeping(self):
        self.start()
        self.patch(STATE, "build: 01-thing", "build: 09-wrong")
        self.assertIn("C2", [c for c, _ in cmd_check.bookkeeping_only(
            cmd_check.validate(layout.repo_root(), BUILD))])

    def test_a_clean_check_awaiting_signoff_shows_the_gate(self):
        self.through_requirements()
        self.ok("phase", "2-design")
        self.patch(DESIGN, "| # | Satisfied by |\n|---|---|",
                   "| # | Satisfied by |\n|---|---|\n| M1 | The thing doer |")
        self.ok("evidence", "echo proof")
        self.log(DESIGN)
        self.set(STATE, status="awaiting-signoff")
        text = self.ok("check", BUILD)
        self.assertIn("🚦  SIGN-OFF NEEDED: feat/01-thing · Design", text)
        self.assertIn("You're approving: the design", text)
        self.assertIn('say "signed off"', text)

    def test_no_banner_while_in_progress(self):
        self.through_requirements()
        self.assertNotIn("SIGN-OFF NEEDED", self.run_cmd("check")[1])


# ======================================================================== sign-off

class TestSignoff(Base):
    def test_refuses_while_check_fails(self):
        self.start()
        self.ok("phase", "1-requirements")
        code, text = self.run_cmd("signoff")
        self.assertEqual(code, 1)
        self.assertIn("C7", text)
        self.assertEqual(state.read(STATE)[0].get("signed_off"), [])

    def test_records_the_phase_and_who(self):
        self.through_requirements()
        fm, _ = state.read(STATE)
        self.assertEqual(fm["signed_off"], ["1-requirements"])
        self.assertEqual(fm["signed_off_by"], ["1-requirements=t"])

    def test_the_passed_banner_names_the_next_slash_command(self):
        text = self.through_requirements()
        self.assertIn("✅  SIGNED OFF: feat/01-thing · Requirements", text)
        self.assertIn("Next: /pipeline-design on Opus, in a fresh session (claude --model opus)",
                      text)
        self.assertIn("updated %s" % STATE, text)

    def test_development_is_accepted_by_uat_without_a_commit(self):
        self.through_development()
        fm, _ = state.read(STATE)
        self.assertIn("3-development", fm["signed_off"])
        self.assertNotIn("accepted", fm)

    def test_review_refuses_a_dirty_tree(self):
        self.through_development()
        self.review()
        code, text = self.run_cmd("signoff")
        self.assertEqual(code, 1)
        self.assertIn("not clean", text)
        self.assertIn("git add", text)  # the suggested commits come with the refusal

    def test_review_pins_the_reviewed_commit(self):
        self.through_development()
        self.review()
        self.commit()
        head = self.head()
        text = self.ok("signoff")
        self.assertEqual(state.read(STATE)[0]["accepted"], head)
        self.assertIn("another build in feat", text)
        self.assertIn("/pipeline-publish", text)

    def test_a_version_still_building_has_no_gate(self):
        self.start()
        code, text = self.run_cmd("signoff", V)
        self.assertEqual(code, 1)
        self.assertIn("still building", text)


# ======================================================================== publish

class TestPublish(Base):
    def test_waits_for_every_build_to_be_reviewed(self):
        self.through_requirements()
        code, text = self.run_cmd("phase", "publish")
        self.assertEqual(code, 1)
        self.assertIn("feat/01-thing is in 1-requirements", text)

    def test_open_scope_blocks_approval(self):
        self.through_review(owed="live page")
        self.prepare_publish()
        self.patch(VERSION, "| V1 | The thing | done |",
                   "| V1 | The thing | done |\n| V2 | Later thing | planned |")
        self.commit()
        code, text = self.run_cmd("signoff", V)
        self.assertEqual(code, 1)
        self.assertIn("scope item V2 is still open", text)

    def test_every_owed_check_needs_a_live_row(self):
        self.through_review(owed="live page")
        self.prepare_publish(live_rows="")
        self.commit()
        code, text = self.run_cmd("signoff", V)
        self.assertEqual(code, 1)
        self.assertIn("C25", text)
        self.assertIn("01/M1", text)

    def test_approval_pins_the_commit_and_waits_for_go_live(self):
        self.through_review(owed="live page")
        self.prepare_publish()
        self.commit()
        head = self.head()
        text = self.ok("signoff", V)
        fm, _ = state.read(VERSION)
        self.assertEqual(fm["approved"], head)
        self.assertEqual(fm["signed_off"], ["publish"])
        self.assertEqual(fm["step"], "live")
        self.assertIn("✅  SIGNED OFF: feat · Publish", text)
        self.assertIn("/pipeline-live on Haiku", text)

    def test_approval_refuses_a_dirty_tree(self):
        self.through_review(owed="live page")
        self.prepare_publish()
        code, text = self.run_cmd("signoff", V)
        self.assertEqual(code, 1)
        self.assertIn("not clean", text)

    def test_the_gate_banner_at_publish(self):
        self.through_review(owed="live page")
        self.prepare_publish()
        self.set(VERSION, status="awaiting-signoff")
        self.commit()
        text = self.ok("check", V)
        self.assertIn("🚦  SIGN-OFF NEEDED: feat · Publish", text)

    def test_show_prints_the_merge_command_once_the_approval_is_committed(self):
        self.approve()
        self.assertIn("commit the approval", self.ok("version", "show"))
        self.commit("approval")
        self.assertIn("git merge %s" % self.head()[:12], self.ok("version", "show"))

    def test_an_unfinished_build_from_another_version_is_named(self):
        self.through_review(owed="live page")
        self.prepare_publish()
        self.write("docs/development/stray/version.md",
                   self.read(VERSION).replace("version: feat", "version: stray")
                   .replace("branch: feat", "branch: elsewhere"))
        self.write("docs/development/stray/01-half/0-build.md",
                   self.read(STATE).replace("build: 01-thing", "build: 01-half")
                   .replace("signed_off: 1-requirements, 2-design, 3-development, 4-review",
                            "signed_off: 1-requirements"))
        self.set("docs/development/stray/01-half/0-build.md", phase="2-design",
                 status="in-progress", signed_off=["1-requirements"])
        self.commit()
        code, text = self.run_cmd("signoff", V)
        self.assertEqual(code, 1)
        self.assertIn("C29", text)
        self.patch(VERSION, "| Build | Phase in the commit | Why it can go live | Agreed |\n"
                            "|---|---|---|---|",
                   "| Build | Phase in the commit | Why it can go live | Agreed |\n"
                   "|---|---|---|---|\n| stray/01-half | 2-design | no code yet | 2026-10-26 |")
        self.commit()
        self.ok("signoff", V)

    def test_an_earlier_version_waiting_to_go_live_comes_first(self):
        self.approve()
        self.commit("approval")
        self.ok("version", "new", "feat-two")
        self.ok("new", "next")
        b2 = "docs/development/feat-two/01-next"
        self.set(b2 + "/0-build.md", signed_off=list(model.PHASES), phase="4-review",
                 status="signed-off")
        v2 = "docs/development/feat-two/version.md"
        self.set(v2, step="publish")
        self.commit()
        problems = cmd_check.publish_problems(layout.repo_root(), "feat-two",
                                              state.read(v2)[0])
        self.assertIn("C32", [c for c, _ in problems])


# ======================================================================== live

class TestLive(Base):
    def test_refuses_until_merged(self):
        self.approve()
        self.commit("approval")
        self.record_live()
        code, text = self.run_cmd("signoff", V)
        self.assertEqual(code, 1)
        self.assertIn("is not in main yet", text)

    def test_tags_the_commit_where_it_went_live_not_head(self):
        self.approve()
        target, merged = self.merge_approval()
        self.write("later.txt", "next version's work\n")
        self.commit("later")
        self.record_live()
        text = self.ok("signoff", V)
        self.assertEqual(git("rev-list", "-n", "1", "vfeat"), merged)
        self.assertNotEqual(git("rev-list", "-n", "1", "vfeat"), self.head())
        self.assertIn("git push", text)
        fm, _ = state.read(VERSION)
        self.assertEqual((fm["live"], fm["signed_off"]), (merged, ["publish", "live"]))

    def test_a_fast_forward_tags_the_approval_itself(self):
        self.approve()
        self.commit("approval")
        target = self.head()
        git("switch", "-q", "main")
        git("merge", "-q", "--ff-only", target)
        git("switch", "-q", "feat")
        self.record_live()
        self.ok("signoff", V)
        self.assertEqual(git("rev-list", "-n", "1", "vfeat"), target)

    def test_every_live_check_needs_a_result(self):
        self.approve()
        self.merge_approval()
        self.patch(VERSION, "## What went live\n", "## What went live\n\nmain.\n")
        code, text = self.run_cmd("signoff", V)
        self.assertEqual(code, 1)
        self.assertIn("01/M1's live check has no result yet", text)

    def test_what_went_live_is_recorded(self):
        self.approve()
        self.merge_approval()
        self.patch(VERSION, "| waits for go-live |", "| Pass |")
        code, text = self.run_cmd("signoff", V)
        self.assertEqual(code, 1)
        self.assertIn("What went live is empty", text)

    def test_two_developers_two_branches(self):
        """One branch takes an approved version live while its next version is under way; a
        teammate's unfinished build reached main first and must be acknowledged."""
        self.approve()
        target, _ = self.merge_approval()
        # the next version starts on the same branch; its work never reaches main
        self.ok("version", "new", "feat-two")
        self.ok("new", "next")
        self.commit("next version under way")
        # a teammate's half-built version is merged into main by mistake
        git("switch", "-q", "-c", "theirs", "main")
        git("config", "user.name", "u")
        self.ok("version", "new", "theirs")
        self.ok("new", "half")
        self.commit("their work")
        git("switch", "-q", "main")
        git("merge", "-q", "--no-ff", "-m", "merge theirs", "theirs")
        git("switch", "-q", "feat")
        git("config", "user.name", "t")
        self.record_live()
        code, text = self.run_cmd("signoff", V)
        self.assertEqual(code, 1)
        self.assertIn("theirs/01-half is unfinished", text)
        self.assertNotIn("feat-two", text, "the branch's next version never reached main")
        self.patch(VERSION, "| Build | Phase in the commit | Why it can go live | Agreed |\n"
                            "|---|---|---|---|",
                   "| Build | Phase in the commit | Why it can go live | Agreed |\n"
                   "|---|---|---|---|\n| theirs/01-half | 1-requirements | documents only | "
                   "2026-10-26 |")
        self.ok("signoff", V)
        tagged = git("rev-list", "-n", "1", "vfeat")
        self.assertTrue(gitread.is_ancestor(".", target, tagged))
        listed = git("ls-tree", "-r", "--name-only", tagged, "docs/development")
        self.assertNotIn("feat-two", listed)
        self.assertEqual(layout.open_versions(layout.repo_root(), "feat"), ["feat-two"])

    def test_a_live_version_without_its_tag_is_drift(self):
        self.ok("version", "new", V)
        self.set(VERSION, signed_off=["publish", "live"], step="live", status="signed-off")
        self.assertIn("C13", [c for c, _ in cmd_check.validate_version(layout.repo_root(), V)])


# ======================================================================== small

class TestSmall(Base):
    def test_a_small_version_end_to_end(self):
        self.ok("version", "new", V, "--small")
        self.patch(VERSION, "| M1 |  |  | proposed |",
                   "| M1 | Do the thing | `make demo` | 2026-10-08 |")
        self.accept(path=VERSION)
        self.patch(VERSION, "## Go-live checklist\n", "## Go-live checklist\n\n1. Merge.\n")
        self.patch(VERSION, "## Release notes\n", "## Release notes\n\nThe thing.\n")
        self.patch(VERSION, "## Rolling back\n", "## Rolling back\n\nRedeploy.\n")
        self.patch(VERSION, "| # | Check | What to do and look for | Result |\n|---|---|---|---|",
                   "| # | Check | What to do and look for | Result |\n|---|---|---|---|\n"
                   "| L1 | It works live | open it | waits for go-live |")
        self.log(VERSION)
        self.ok("evidence", "echo proof")
        self.commit()
        text = self.ok("signoff")
        self.assertIn("SIGNED OFF: feat · Small version", text)
        self.merge_approval()
        self.record_live()
        self.ok("signoff")
        self.assertTrue(git("tag", "--list", "vfeat"))

    def test_the_single_signoff_needs_uat(self):
        self.ok("version", "new", V, "--small")
        self.patch(VERSION, "| M1 |  |  | proposed |",
                   "| M1 | Do the thing | `make demo` | 2026-10-08 |")
        self.commit()
        code, text = self.run_cmd("signoff")
        self.assertEqual(code, 1)
        self.assertIn("C17", text)


# ======================================================================== status

class TestStatus(Base):
    def test_shows_branch_version_and_builds(self):
        self.through_requirements()
        text = self.ok("status")
        self.assertIn("branch feat", text)
        self.assertIn("version feat · standard · building", text)
        self.assertIn("01-thing", text)
        self.assertIn("file: %s" % VERSION, text)

    def test_all_reads_every_branch(self):
        self.through_requirements()
        self.commit()
        git("switch", "-q", "main")
        text = self.ok("status", "--all")
        self.assertIn("feat (", text)
        self.assertIn("version feat", text)
        self.assertIn("01-thing", text)

    def test_detail_names_the_documents(self):
        self.through_requirements()
        text = self.ok("status", BUILD)
        self.assertIn("[x] %s (signed off)" % REQS, text)


# ======================================================================== the hook

class TestHook(Base):
    def hook(self):
        found = subprocess.run([sys.executable, GATE_SCRIPT], input=json.dumps({"cwd": self.tmp}),
                               capture_output=True, text=True)
        return found.returncode, found.stdout, found.stderr

    def test_silent_outside_pipeline(self):
        self.assertEqual(self.hook(), (0, "", ""))

    def test_reminds_the_developer_of_a_waiting_gate(self):
        self.through_requirements()
        self.set(STATE, status="awaiting-signoff", phase="1-requirements")
        code, out, _ = self.hook()
        self.assertEqual(code, 0)
        self.assertIn("🚦 feat/01-thing · Requirements is waiting for your sign-off",
                      json.loads(out)["systemMessage"])

    def test_blocks_on_drift(self):
        self.start()
        self.patch(STATE, "build: 01-thing", "build: 09-wrong")
        code, _, err = self.hook()
        self.assertEqual(code, 2)
        self.assertIn("C2", err)

    def test_newer_documents_fail_open(self):
        self.start()
        self.set(STATE, format="9", phase="9-unknown", status="weird")
        self.assertEqual(self.hook()[0], 0)

    def test_a_teammates_work_is_theirs(self):
        self.start()
        self.patch(STATE, "build: 01-thing", "build: 09-wrong")
        self.set(STATE, owner="someone else")
        self.set(VERSION, owner="someone else")
        self.assertEqual(self.hook()[0], 0)


# ======================================================================== upgrade

class TestUpgrade(Base):
    OLD = "docs/development/ST261021.feat.01.slt-oversight"

    def old_build(self, phase="5-publish"):
        self.write(self.OLD + "/0-build.md", (
            "---\nbuild: ST261021.feat.01.slt-oversight\nphase: %s\nstatus: in-progress\n"
            "size: standard\nowner: t\nformat: 2\nsigned_off: 1-requirements, 2-design, "
            "3-development, 4-review\nsigned_off_by: 4-review=t, 5-publish=t\nversion: none\n"
            "gate: g\nnext: n\nupdated: 2026-10-26\n---\n\n# Build ST261021 — SLT oversight\n\n"
            "## Open questions\n\n| # | Question | Status |\n|---|---|---|\n" % phase))
        self.write(self.OLD + "/4-review.md", "# Review\n\n## Requirements met\n\n"
                   "| # | Requirement | At development | Now | Owed to publish |\n|---|---|---|---|---|\n"
                   "| M1 | x | Pass | Pass | live |\n\n[brief](../../project.md)\n")
        for phase in ("1-requirements", "2-design", "3-development"):
            self.write("%s/%s.md" % (self.OLD, phase), "# %s\n" % phase)
        self.write(self.OLD + "/5-publish.md", "# Publish\n\n[all](../README.md)\n")
        self.write("docs/development/README.md", "# Development\n")

    def test_lists_what_needs_moving(self):
        self.old_build()
        text = self.ok("format", "--upgrade")
        self.assertIn("pipeline format --upgrade ST261021.feat.01.slt-oversight --version <name>",
                      text)

    def test_moves_a_build_into_a_version(self):
        self.old_build()
        text = self.ok("format", "--upgrade", "ST261021.feat.01.slt-oversight",
                       "--version", "teacher-dashboard")
        new = "docs/development/teacher-dashboard/01-slt-oversight"
        self.assertFalse(os.path.exists(self.OLD))
        fm, _ = state.read(new + "/0-build.md")
        self.assertEqual(fm["build"], "01-slt-oversight")
        self.assertEqual(fm["phase"], "4-review")
        self.assertEqual(fm["status"], "signed-off")
        self.assertEqual(fm["format"], "3")
        for gone in ("size", "version"):
            self.assertNotIn(gone, fm)
        self.assertEqual(fm["signed_off_by"], ["4-review=t"])
        self.assertIn("| Owed to go-live |", self.read(new + "/4-review.md"))
        self.assertIn("](../../../project.md)", self.read(new + "/4-review.md"))
        self.assertIn("](../../README.md)", self.read(new + "/5-publish.md"))
        self.assertIn("fold %s/5-publish.md" % new, text)
        vfm, _ = state.read("docs/development/teacher-dashboard/version.md")
        self.assertEqual((vfm["branch"], vfm["owner"]), ("feat", "t"))
        problems = cmd_check.validate(layout.repo_root(), "teacher-dashboard/01-slt-oversight")
        self.assertEqual([c for c, _ in cmd_check.bookkeeping_only(problems)], [])
        self.assertEqual(versions.owed("teacher-dashboard/01-slt-oversight",
                                       self.read(new + "/4-review.md")), ["01/M1"])

    def test_a_second_build_joins_the_same_version(self):
        self.old_build()
        self.ok("format", "--upgrade", "ST261021.feat.01.slt-oversight", "--version", "td")
        other = "docs/development/ST261022.feat.01.next-thing"
        self.write(other + "/0-build.md", self.read(
            "docs/development/td/01-slt-oversight/0-build.md").replace(
            "build: 01-slt-oversight", "build: ST261022.feat.01.next-thing"))
        self.ok("format", "--upgrade", "ST261022.feat.01.next-thing", "--version", "td")
        self.assertTrue(os.path.exists("docs/development/td/02-next-thing/0-build.md"))


# ======================================================================== carried over

class TestEvidence(Base):
    def test_records_a_failing_command(self):
        self.through_requirements()
        self.ok("phase", "2-design")
        text = self.ok("evidence", "false")
        self.assertIn("[exit 1]", self.read(DESIGN))
        self.assertIn("updated %s" % DESIGN, text)

    def test_runs_under_bash(self):
        self.through_requirements()
        self.ok("phase", "2-design")
        self.ok("evidence", "[[ 1 == 1 ]] && echo bash")
        self.assertIn("\nbash\n", self.read(DESIGN))

    def test_quotes_into_the_version_at_publish(self):
        self.through_review()
        self.ok("phase", "publish")
        self.ok("evidence", "echo proof")
        self.assertIn("$ echo proof", self.read(VERSION))


class TestNext(Base):
    def test_sets_and_is_idempotent(self):
        self.start()
        self.ok("next", "The developer reviews the M4 split")
        self.assertEqual(state.read(STATE)[0]["next"], "The developer reviews the M4 split")
        self.assertIn("already reads", self.ok("next", "The developer reviews the M4 split"))

    def test_falls_back_to_the_version(self):
        self.through_review()
        self.ok("next", "publish when ready")
        self.assertEqual(state.read(VERSION)[0]["next"], "publish when ready")

    def test_refuses_empty(self):
        self.start()
        self.assertEqual(self.run_cmd("next", "   ")[0], 1)


class TestStateRoundTrip(Base):
    def test_body_is_preserved_byte_for_byte(self):
        self.start()
        for path in (STATE, VERSION):
            fm, body = state.read(path)
            state.write(path, fm, body)
            self.assertEqual(state.read(path)[1], body)

    def test_unclosed_front_matter_is_an_error(self):
        with self.assertRaises(state.StateError):
            state.parse("---\nbuild: a\n")


class TestProject(Base):
    def test_reads_a_fact(self):
        self.assertIn("python3", self.ok("project", "test"))

    def test_blank_fact_is_a_failure(self):
        self.assertEqual(self.run_cmd("project", "lint")[0], 1)


class TestFormat(Base):
    def test_renames_and_adds_sections_without_touching_prose(self):
        self.through_design()
        self.patch(DESIGN, "### Feature plan", "### Slice plan")
        self.patch(DESIGN, "### Data\n", "### Data\n\nWe keep it in one file.\n")
        text = self.ok("format")
        design = self.read(DESIGN)
        self.assertIn("renamed ### Slice plan -> Feature plan", text)
        self.assertNotIn("Slice plan", design)
        self.assertIn("We keep it in one file.", design)

    def test_running_twice_changes_nothing(self):
        self.through_design()
        self.ok("format")
        before = {p: self.read(p) for p in (STATE, REQS, DESIGN, VERSION)}
        self.assertIn("already in the current layout", self.ok("format"))
        self.assertEqual(before, {p: self.read(p) for p in before})


class TestAbandon(Base):
    def begin(self):
        self.write("src/app.py", "old\n")
        self.commit()
        self.through_requirements()
        self.commit()
        self.write("src/app.py", "new\n")
        self.write("src/added.py", "new file\n")
        self.commit()

    def test_rolls_back_code_and_keeps_documents(self):
        self.begin()
        self.ok("abandon")
        self.assertEqual(self.read("src/app.py"), "old\n")
        self.assertFalse(os.path.exists("src/added.py"))
        self.assertTrue(os.path.exists(REQS))
        self.assertEqual(state.read(STATE)[0]["status"], "abandoned")

    def test_a_version_is_abandoned_after_its_builds(self):
        self.begin()
        code, text = self.run_cmd("abandon", V)
        self.assertEqual(code, 1)
        self.assertIn("pipeline abandon feat/01-thing", text)
        self.ok("abandon")
        self.commit()
        self.ok("abandon", V)
        self.assertEqual(state.read(VERSION)[0]["status"], "abandoned")
        self.ok("version", "new", "fresh")  # the branch is free again


class TestSuggest(Base):
    def test_version_documents_and_code_are_kept_apart(self):
        self.start()
        self.write("Metis/Code.cs", "m\n")
        self.write("docs/development/other/version.md", "theirs\n")
        text = self.ok("suggest")
        self.assertIn("documents (version feat)", text)
        self.assertIn("commit 1 of 2: Metis", text)
        self.assertIn("another version's documents", text.split("check before committing")[1])

    def test_git_is_only_read(self):
        for verb in ("commit", "add", "push", "tag", "reset", "checkout", "stash", "merge"):
            with self.assertRaises(gitread.NotReadOnly):
                gitread.read(".", verb)
        with open(os.path.join(os.path.dirname(gitread.__file__), "cmd_suggest.py"),
                  encoding="utf-8") as fh:
            self.assertNotIn("subprocess", fh.read())


class TestVersionRules(unittest.TestCase):
    """The rules alone, without a repository."""

    def test_scope_rows_left_planned_are_open(self):
        doc = ("## Scope\n\n| # | Feature | Status |\n|---|---|---|\n| V1 | a | done |\n"
               "| V2 | b | planned |\n| V3 | c | moved to next |\n")
        self.assertEqual([m.split()[2] for _, m in versions.scope_open(doc)], ["V2"])

    def test_owed_reads_the_last_column(self):
        review = ("## Requirements met\n\n| # | R | Dev | Now | Owed to go-live |\n"
                  "|---|---|---|---|---|\n| M1 | a | Pass | Pass | live page |\n"
                  "| M2 | b | Pass | Pass | — |\n")
        self.assertEqual(versions.owed("v/03-x", review), ["03/M1"])

    def test_a_stray_needs_a_dated_agreement(self):
        at = {"v/01-a": {"signed_off": list(model.PHASES)},
              "w/01-b": {"phase": "2-design", "signed_off": ["1-requirements"]}}
        doc = ("## Also in this commit\n\n| Build | Phase | Why | Agreed |\n|---|---|---|---|\n"
               "| w/01-b | 2-design | no code | proposed |\n")
        self.assertEqual([c for c, _ in versions.strays("v", at, doc, "abc")], ["C29"])
        doc = doc.replace("proposed", "2026-10-26")
        self.assertEqual(versions.strays("v", at, doc, "abc"), [])


if __name__ == "__main__":
    unittest.main()
