#!/usr/bin/env python3
"""Exact one-time repo-owned merged branch-name cleanup. No hosting or DB access."""
import json
import os
import re
import subprocess
import sys
import urllib.parse
import urllib.request
from pathlib import Path

OP_BRANCH="ops/cleanup-merged-first-tranche-20270101"
APPROVAL="owner-approved-exact-first-tranche-20270101"
SCOPES={
  "Beer-Universe/open-brew": {
    "anchor": "main",
    "anchor_sha": "fa651773378cad352f6f6a359fcdb48d3b98af00",
    "targets": {
      "draft/open-brew-1.0-ingredients": "961a9e718252634375b9d4d54b9397b1153ef635"
    }
  }
}
HEX=re.compile(r"[a-f0-9]{40}\Z")
ACTIVE={"queued","in_progress","waiting","pending","requested","action_required"}
class Stop(Exception): pass
def need(ok,why):
    if not ok: raise Stop(why)
def no_redirect(*args): return None
class NoRedirect(urllib.request.HTTPRedirectHandler):
    redirect_request=no_redirect

def policy_check(repo,p):
    need(repo in SCOPES,"wrong-repository")
    need(type(p) is dict and set(p)=={"version","repository","approved","owner_approval","external_refs_checked","scope"},"manifest-shape")
    need(p["version"]==1 and p["repository"]==repo and p["approved"] is True and p["owner_approval"]==APPROVAL and p["external_refs_checked"] is True,"approval-missing")
    need(p["scope"]==SCOPES[repo],"scope-changed")
    return SCOPES[repo]

def context(env):
    need(env.get("GITHUB_EVENT_NAME")=="push" and env.get("GITHUB_RUN_ATTEMPT")=="1" and env.get("GITHUB_REF")=="refs/heads/"+OP_BRANCH,"wrong-run-context")
    repo=env.get("GITHUB_REPOSITORY")
    need(repo in SCOPES,"wrong-repository")
    return repo

def git(*args):
    env={k:v for k,v in os.environ.items() if not k.startswith("GIT_TRACE") and k!="GIT_CURL_VERBOSE"}
    env["GIT_TERMINAL_PROMPT"]="0"
    try:
        r=subprocess.run(["git",*args],capture_output=True,text=True,timeout=45,env=env)
    except Exception:raise Stop("git-process-error") from None
    if r.returncode!=0: raise Stop("git-command-refused")
    need(len(r.stdout)<=512000,"git-output-bound")
    return r.stdout.strip()

def parse_heads(text):
    rows={}
    for l in text.splitlines():
        bits=l.split("\t")
        need(len(bits)==2 and HEX.fullmatch(bits[0]) and bits[1].startswith("refs/heads/"),"remote-ref-format")
        n=bits[1][11:]
        need(n and n not in rows,"duplicate-remote-ref")
        rows[n]=bits[0]
    return rows

def guard_heads(rows,scope):
    need(rows.get(scope["anchor"])==scope["anchor_sha"],"anchor-changed")
    need(all(rows.get(b)==sha for b,sha in scope["targets"].items()),"target-changed-or-missing")

def remote_check(run,repo):
    expect={"https://github.com/"+repo,"https://github.com/"+repo+".git"}
    need(run("remote","get-url","origin") in expect and run("remote","get-url","--push","origin") in expect,"wrong-origin")

def push_args(scope, dry=False):
    # These are explicit compare-and-delete leases; every refspec has no
    # source object. Never a nonzero ref update, --force, wildcard, or mirror.
    args=["push","--porcelain","--atomic"]
    if dry:args.append("--dry-run")
    for n,sha in sorted(scope["targets"].items()):
        need(n not in ("main","master","staging",OP_BRANCH) and HEX.fullmatch(sha),"invalid-target")
        args.append("--force-with-lease=refs/heads/"+n+":"+sha)
    args.append("origin")
    args+= [":refs/heads/"+n for n in sorted(scope["targets"])]
    return args

class API:
    def __init__(self,repo,token):
        need(repo in SCOPES and isinstance(token,str) and token,"api-context")
        self.base="https://api.github.com/repos/"+repo
        self.token=token
        self.open=urllib.request.build_opener(NoRedirect())
    def get(self,path):
        need(path.startswith("/") and not path.startswith("//") and not any(x in path for x in ("\r","\n","#")),"api-path")
        req=urllib.request.Request(self.base+path,headers={"Authorization":"Bearer "+self.token,
            "Accept":"application/vnd.github+json","X-GitHub-Api-Version":"2022-11-28","User-Agent":"Repository exact branch cleanup"})
        try:
            with self.open.open(req,timeout=10) as r:
                need(r.status==200,"api-status")
                # Refuse pagination ambiguity, don't silently drop an active PR or run.
                need('rel="next"' not in r.headers.get("Link",""),"api-pagination")
                data=r.read(1024*1024+1)
                need(len(data)<=1024*1024,"api-output-bound")
                return json.loads(data)
        except Stop: raise
        except Exception:raise Stop("api-unavailable") from None
    def branch(self,n):
        return self.get("/branches/"+urllib.parse.quote(n,safe=""))
    def prs(self):
        return self.get("/pulls?state=open&per_page=100")
    def runs(self,n):
        return self.get("/actions/runs?branch="+urllib.parse.quote(n,safe="")+"&per_page=100")

def deps_check(api,scope,repo):
    anchor=api.branch(scope["anchor"])
    need(anchor.get("commit",{}).get("sha")==scope["anchor_sha"],"api-anchor-changed")
    for n,sha in scope["targets"].items():
        obj=api.branch(n)
        need(obj.get("name")==n and obj.get("commit",{}).get("sha")==sha and obj.get("protected") is False,"api-target-changed-or-protected")
        d=api.runs(n)
        rr=d.get("workflow_runs")
        need(type(rr) is list and d.get("total_count")==len(rr),"workflow-coverage")
        need(all(x.get("status")=="completed" for x in rr),"branch-workflow-active")
    prs=api.prs()
    need(type(prs) is list,"pr-coverage")
    for p in prs:
        for side in ("head","base"):
            r=p.get(side,{}); remote=r.get("repo") or {}
            need(not(r.get("ref") in scope["targets"] and remote.get("full_name") in (repo,None)),"branch-pr-active")

def ancestry_check(run,scope):
    for sha in scope["targets"].values():
        need(run("merge-base",sha,scope["anchor_sha"])==sha,"unique-history")
        need(run("rev-list","--count",scope["anchor_sha"]+".."+sha)=="0","unique-commit-count")

def execute(repo,p,api,run=git):
    scope=policy_check(repo,p)
    remote_check(run,repo)
    before=parse_heads(run("ls-remote","--heads","origin"))
    guard_heads(before,scope)
    deps_check(api,scope,repo)
    ancestry_check(run,scope)
    # Test the exact single atomic compare-and-delete command without mutation.
    run(*push_args(scope,True))
    # Revalidate dependencies and all tips immediately before the single real push.
    deps_check(api,scope,repo)
    immediate=parse_heads(run("ls-remote","--heads","origin"))
    guard_heads(immediate,scope)
    # No force update, no history rewrite. All targets must still equal the
    # approving SHA, and Git must advertise atomic push support. No fallback.
    run(*push_args(scope))
    after=parse_heads(run("ls-remote","--heads","origin"))
    gone={n:sha for n,sha in scope["targets"].items() if n not in after}
    need(gone==scope["targets"],"post-verification-missing-deletions")
    need(after.get(scope["anchor"])==scope["anchor_sha"],"post-verification-anchor-changed")
    expected={n:sha for n,sha in immediate.items() if n not in scope["targets"]}
    return {"repository":repo,"anchor":scope["anchor"],"anchor_sha":scope["anchor_sha"],"before":len(immediate),"after":len(after),
        "deleted_count":len(gone),"deleted_recovery_shas":gone,"unrelated_ref_changes_observed":after!=expected,
        "runtime_writes":False,"database_access":False,"history_rewritten":False}

def distinct(pairs):
    out={}
    for k,v in pairs:
        need(k not in out,"duplicate-manifest-key");out[k]=v
    return out

def main():
    try:
        repo=context(os.environ)
        p=Path(__file__).with_name("cleanup-first-tranche-policy.json")
        need(p.is_file() and not p.is_symlink() and p.stat().st_size<=65536,"manifest-file")
        manifest=json.loads(p.read_bytes(),object_pairs_hook=distinct)
        policy_check(repo,manifest)
        r=execute(repo,manifest,API(repo,os.environ.get("GITHUB_TOKEN")))
        print("MERGED_REF_CLEANUP="+json.dumps(r,sort_keys=True,separators=(",",":")),flush=True);return 0
    except Stop as e:
        print("MERGED_REF_CLEANUP_STOPPED="+e.args[0],flush=True);return 1
    except Exception:
        print("MERGED_REF_CLEANUP_STOPPED=unexpected-input-or-transport",flush=True);return 1

if __name__=="__main__":sys.exit(main())
