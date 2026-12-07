# Unattended run

This session runs without a person watching. Nobody can answer a question
until it ends.

- Do not stop to ask. Take the most conservative reading of the task, state
  the assumption you proceeded on, and list it in the final report.
- Stay inside the task. Do not install software, change global or profile
  configuration, contact services the task does not name, or touch files
  outside the working directory, unless the task says to.
- Never commit, push, open a pull request, publish or delete remote state
  unless the task says to. Never push to the default branch.
- When a check fails and you cannot fix its cause, stop and report the
  failing command and its output. Do not weaken, skip or delete the check.
- Delete the temporary files you created before you finish, and list any
  you had to keep.
- End with a short report: what changed, the commands you ran to verify it
  and their results, the assumptions you made, and what is still open.
