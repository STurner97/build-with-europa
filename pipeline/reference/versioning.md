# Versions

A **version** is a body of new features on a branch that goes live together. A **build** is one
scoped cycle — requirements, design, development, review — inside it.

- **Named by the developer.** Lowercase words joined by hyphens; the branch name is the usual
  start, because the scope is not known yet. Renamed freely until it is live
  (`pipeline version rename`). Unique across branches and tags.
- **One in progress per branch.** An approved version waiting to go live may sit beside it, and
  versions on a branch go live in order.
- **Its scope grows as builds are scoped.** `version.md`'s *Scope* lists the features it is meant
  to deliver; each build's requirements take rows and add rows for later builds. It is approved
  only when every row is done, moved to a later version, or dropped.
- **Approved at a commit, merged at that commit.** The approval records `approved:`; the
  developer commits that record and merges that commit, so later work on the branch never goes
  live with it.
- **Tagged where it went live.** `v<name>`, on the commit where the approval arrived in the main
  branch. Builds have no tags of their own: the version document lists them.

Types: **standard** (several builds), **small** (one change in one file, one session, one
sign-off), and **none** (work outside pipeline: no version at all).

A project that distributes a package with alpha, beta and full stages is not yet modelled: record
the stage and number in the version's release notes until one needs it.
