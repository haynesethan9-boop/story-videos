# Daily love-story Shorts run

Each day, make 5 new episodes and schedule them on YouTube at 9 AM, 12 PM, 3 PM, 6 PM and 9 PM (America/New_York).

## Slots and lanes
`state.json` maps each slot to a lane (A, B, C). Lane A gets three slots a day (9, 12, 6), B gets 3 PM, C gets 9 PM.
Each lane runs one series. The next episode of a lane is `last_episode + 1`, in slot order.

## Writing an episode
- Read every earlier episode of that series in `stories/` first and continue the plot exactly; keep names, places and details consistent.
- Format: JSON like the existing files: series, episode, contact, hook, next, messages (["me"|"them", text]).
- 14-18 short messages, lowercase texting style, about 45-50 seconds on screen.
- `hook`: one line under 50 characters that makes someone stop scrolling.
- End on a cliffhanger. The 6 PM lane-A episode gets the biggest one.
- `next`: the exact time the following part airs, e.g. "Part 5 at 12 PM" or "Part 4 tomorrow at 9 AM" (work it out from the slot map).
- When a series reaches `planned_length`, write a satisfying ending; its `next` becomes "New story tomorrow". Move it to `finished_series` and start a brand-new original series in that lane the next day (new title, slug, planned_length 6-9).
- Content rules: romance stays sweet and PG. Characters are college students or adults (18+). No sexual content, no real people, no brands, no copyrighted songs, lyrics or characters.

## Building and posting
1. `python3 tools/render_episode.py stories/<slug>_ep<N>.json "videos/<slug>-part-<N>.mp4"`, then delete the `_frames` folder it creates.
2. Look at one mid-video frame to check the layout before posting.
3. Commit and push the stories, videos and `state.json` to `main`.
4. Upload each with the Windsor.ai YouTube `upload_video` action (account from state.json):
   video_url `https://raw.githubusercontent.com/haynesethan9-boop/story-videos/main/videos/<file>`,
   privacy_status `private`, publish_at the slot time with -05:00 offset (or -04:00 during daylight time), made_for_kids false, category_id 22,
   title = catchy line + " #shorts" (under 100 chars),
   description = "<Series> — Part N. Text message love story, new parts every day. Follow so you don't miss the next one.\n\n#lovestory #textstory #romance #shorts".
5. Record each upload in `state.json` `posted`, update `last_episode` and `last_run_date`, commit and push.
6. If a slot's time has already passed when the run happens, publish that one immediately as public instead of scheduling it.
