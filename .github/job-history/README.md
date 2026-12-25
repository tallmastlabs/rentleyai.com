# Job boards, day by day

One small file a day, written by the workflow remote-ml-jobs. It holds what the public Greenhouse and Lever job boards we read showed that day: post id, title, place, the board's own posting date and, on Greenhouse, the number of the job behind the post. No post texts.

The first file holds every open post. Later files hold only what is new, changed or gone. A board that didn't answer is listed under `unread`; its posts are not counted as gone.

To read it: `python3 -I .github/remote-ml-jobs/history.py .github/job-history` in this repository.

Before you count how long posts stay up:
- Use posts first seen after the first day. The ones already open on the first day are the long-lived ones, and that would stretch the result.
- Posts still open have no end yet. Say so, or use a method that allows for it.
- A post can be missing for a day and come back. Ask for two missing days before you call it gone.
- A repost is a new post for the same job number (Greenhouse) or the same title and place (Lever).

Never add Ashby.
