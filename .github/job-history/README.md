# Job boards, day by day

One small file a day, written by the workflow remote-ml-jobs. It holds what the public Greenhouse and Lever job boards we read showed that day: title, place, the board's own posting date, job numbers, workplace type, team, contract and pay where the board gives them, and when the post was edited. The order of the fields is `FIELDS` in history.py. No post texts.

The first file holds every open post. Later files hold only what is new, changed, edited (only the board's edit date moved) or gone. `read` lists the boards read that day. A board that didn't answer is listed under `unread`; its posts are not counted as gone.

To read it: `python3 -I .github/remote-ml-jobs/history.py .github/job-history` in this repository.

Before you count how long posts stay up:
- Use posts whose `before` is set in `lives()`. The others were already open when we first read that board, also when a board joins later. They are the long-lived ones and would stretch the result.
- Posts still open have no end yet. Say so, or use a method that allows for it.
- A post can be missing for a day and come back. Ask for two missing days before you call it gone.
- A repost is a new post for the same job number and place (Greenhouse) or the same title and place (Lever).

Never add Ashby.
