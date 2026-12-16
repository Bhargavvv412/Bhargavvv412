#!/usr/bin/env python3
"""Rewrite the open-source section of README.md from live GitHub data.

Lists merged pull requests I opened on other people's repositories (only repos
with at least MIN_STARS stars, so throwaway repos never pad the list) and the
ones still in review. Standard library only. Set GITHUB_TOKEN to avoid rate limits.
"""
import json, os, re, time, urllib.parse, urllib.request

USER = "Bhargavvv412"
MIN_STARS = 50
README = "README.md"
START, END = "<!-- OSS:START -->", "<!-- OSS:END -->"


def api(path):
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "profile-readme-updater"}
    if os.environ.get("GITHUB_TOKEN"):
        headers["Authorization"] = "Bearer " + os.environ["GITHUB_TOKEN"]
    req = urllib.request.Request("https://api.github.com" + path, headers=headers)
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def clean(title):
    title = re.sub(r"^\w+(\([^)]*\))?!?:\s*", "", title.strip())
    title = title.replace("|", "\\|")
    if re.match(r"^[a-z]+[A-Z]", title):  # code identifier such as discoverMcpServer
        return title
    return title[:1].upper() + title[1:]


def main():
    q = urllib.parse.quote(f"author:{USER} type:pr -user:{USER}")
    items = api(f"/search/issues?q={q}&sort=created&per_page=100")["items"]
    stars = {}
    for repo in sorted({i["repository_url"].split("repos/")[1] for i in items}):
        time.sleep(1)
        found = api("/search/repositories?q=" + urllib.parse.quote(f"repo:{repo}"))["items"]
        stars[repo] = found[0]["stargazers_count"] if found else 0

    merged, review = [], []
    for i in items:
        repo = i["repository_url"].split("repos/")[1]
        if stars.get(repo, 0) < MIN_STARS:
            continue
        pr = i["pull_request"]
        row = (repo, i["number"], clean(i["title"]), i["html_url"], pr.get("merged_at") or "")
        if pr.get("merged_at"):
            merged.append(row)
        elif i["state"] == "open":
            review.append(row)
    merged.sort(key=lambda r: r[4], reverse=True)

    def badge(repo):
        return f"![stars](https://img.shields.io/github/stars/{repo}?style=flat&label=%E2%98%85&color=555555)"

    projects = len({r[0] for r in merged})
    out = [f"**{len(merged)} merged pull requests across {projects} projects**"
           + (f" · {len(review)} in review" if review else "") + "\n"]
    if merged:
        out += ["| Project | Contribution | PR |", "|---|---|---|"]
        for repo, n, title, url, _ in merged:
            out.append(f"| [**{repo}**](https://github.com/{repo}) {badge(repo)} | {title} | [#{n}]({url}) |")
    if review:
        out += ["", "**In review**", "", "| Project | Contribution | PR |", "|---|---|---|"]
        for repo, n, title, url, _ in review:
            out.append(f"| [**{repo}**](https://github.com/{repo}) {badge(repo)} | {title} | [#{n}]({url}) |")
    out += ["", f"<sub>Generated from [my pull requests](https://github.com/pulls?q=is%3Apr+author%3A{USER}+-user%3A{USER}). Repos under {MIN_STARS} stars are left out.</sub>"]

    text = open(README, encoding="utf-8").read()
    a, b = text.index(START) + len(START), text.index(END)
    new = text[:a] + "\n" + "\n".join(out) + "\n" + text[b:]
    if new != text:
        open(README, "w", encoding="utf-8").write(new)
        print("README updated")
    else:
        print("no change")


if __name__ == "__main__":
    main()
