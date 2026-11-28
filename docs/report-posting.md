# Posting a report

How a report becomes one comment on a pull request or issue: the token, the secret scan and GitHub's size limit.

```sh
flightdeck report experiment <id> --post owner/repo#n [--full-url URL | --gist]
flightdeck report post report.md --to owner/repo#n [--full-url URL | --gist]
```

`--post owner/repo#n` (on `report experiment`) or `report post --to` creates one comment on that PR or issue, or
updates it in place. The comment starts with a hidden marker, `<!-- flightdeck:report:<experiment> -->`.

The token comes from `GITHUB_TOKEN`: a fine-grained token with `issues:write` / `pull_requests:write` on the target
repo, kept in the operator's environment. Posting is flightdeck's only GitHub write.

Before posting, the text is re-scanned with the data plane's secret patterns; a match refuses the post.

Comments are clipped to GitHub's 65,536-character limit, with a link to the full report. `--full-url` takes an
`https://` URL, such as the report committed to the private data repository. `--gist` makes a secret gist of it with
the same token, which then needs the `gist` scope.

Without either, the comment says the full report is not linked; it never points at a local path.

Reports on public repositories must not quote private team code. The default report has counts and intervals only;
per-task rows and trial links need `--details`.

## Next

<div class="af-next" markdown>
- [Reports](reports.md) What the comment contains, and the rule its verdict follows.
- [CLI reference](cli.md#flightdeck-report) Every `report` option.
- [ADR 0002: Public code, private data](decisions/0002-public-code-private-data.md) Why a public report quotes no team code.
</div>
