# Records of the second look

- `brief.txt`: the instruction that both observers got, word for word. The local folder name is replaced by `<folder>`.
- `tasks.txt`: the 60 lines in the order given.
- `pages.json`: the neutral file names and the pages behind them. The observers did not get this file.
- The page images were the guide images of the main reading (the same files that Astra got), copied under the neutral names.

How the 60 lines were chosen: the 28 lines of [differences.md](../differences.md), and for each of their 16 pages two other lines drawn at random from the lines of that page (Python `random.Random(20261217)`, shuffle of the free line numbers, first two). The whole list was then shuffled with the same generator.

Limits of this record: the two observers were subagents of the orchestrator's session (Claude Fable 5.2). Their calls are outside the call log and the access audit of Route V. Their replies came back as text. The orchestrator copied the counts and the sure or unsure flags by hand into [second-look.json](../second-look.json). The positions and notes of the replies are not stored. So the statements on what the observers knew rest on this brief and on the orchestrator's account.
