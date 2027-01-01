#!/usr/bin/env python3
"""Offline branch cleanup safeguards. No GitHub network or real repository mutation."""
import unittest
import cleanup_first_tranche as m

def manifest(repo):
 return {"version":1,"repository":repo,"approved":True,"owner_approval":m.APPROVAL,"external_refs_checked":True,"scope":m.SCOPES[repo]}

class FakeAPI:
 def __init__(self,repo):
  self.scope=m.SCOPES[repo];self.repo=repo;self.pr=[];self.status="completed";self.protected=False
 def branch(self,n):
  return {"name":n,"commit":{"sha":self.scope["anchor_sha"] if n==self.scope["anchor"] else self.scope["targets"][n]},"protected":self.protected}
 def runs(self,n):return {"total_count":1,"workflow_runs":[{"status":self.status}]}
 def prs(self):return self.pr

class FakeGit:
 def __init__(self,repo):
  self.repo=repo; self.scope=m.SCOPES[repo]
  self.heads={self.scope["anchor"]:self.scope["anchor_sha"],**self.scope["targets"],"unrelated":"9"*40}
  self.calls=[];self.dry_failure=False;self.unique=False;self.origin="https://github.com/"+repo
 def __call__(self,*args):
  self.calls.append(args)
  if args[0]=="remote":return self.origin
  if args[0]=="ls-remote":return "\n".join(f"{sha}\trefs/heads/{n}" for n,sha in self.heads.items())
  if args[0]=="merge-base":return "9"*40 if self.unique else args[1]
  if args[0]=="rev-list":return "0"
  if args[0]=="push":
   if "--dry-run" in args:
    if self.dry_failure:raise m.Stop("synthetic-refusal")
    return "dry"
   for b in self.scope["targets"]:del self.heads[b]
   return "synthetic-delete"
  raise AssertionError(args)
 def written(self):return [a for a in self.calls if a[0]=="push" and "--dry-run" not in a]

class Cleanup(unittest.TestCase):
 def setUp(self):
  self.repo="Beer-Universe/open-brew";self.a=FakeAPI(self.repo);self.g=FakeGit(self.repo)
 def test_approved_exact_four(self):
  d=m.execute(self.repo,manifest(self.repo),self.a,self.g)
  self.assertEqual(d["deleted_count"],len(self.a.scope["targets"]))
  self.assertEqual(d["before"]-d["after"],len(self.a.scope["targets"]))
  self.assertFalse(d["unrelated_ref_changes_observed"])
  self.assertEqual(len(self.g.written()),1)
  args=self.g.written()[0];self.assertIn("--atomic",args);self.assertNotIn("--force",args);self.assertNotIn("--mirror",args)
  for n,s in self.a.scope["targets"].items():
   self.assertIn(":refs/heads/"+n,args);self.assertIn("--force-with-lease=refs/heads/"+n+":"+s,args)
  self.assertEqual(set(self.g.heads),{self.a.scope["anchor"],"unrelated"})
 def test_wrong_approval(self):
  x=manifest(self.repo);x["approved"]=False
  with self.assertRaisesRegex(m.Stop,"approval-missing"):m.execute(self.repo,x,self.a,self.g)
  self.assertEqual(self.g.calls,[])
 def test_changed_anchor(self):
  self.g.heads[self.a.scope["anchor"]]="8"*40
  with self.assertRaisesRegex(m.Stop,"anchor-changed"):m.execute(self.repo,manifest(self.repo),self.a,self.g)
  self.assertEqual(self.g.written(),[])
 def test_changed_target(self):
  b=next(iter(self.a.scope["targets"]));self.g.heads[b]="8"*40
  with self.assertRaisesRegex(m.Stop,"target-changed-or-missing"):m.execute(self.repo,manifest(self.repo),self.a,self.g)
  self.assertEqual(self.g.written(),[])
 def test_unique_history(self):
  self.g.unique=True
  with self.assertRaisesRegex(m.Stop,"unique-history"):m.execute(self.repo,manifest(self.repo),self.a,self.g)
  self.assertEqual(self.g.written(),[])
 def test_pr_guard(self):
  b=next(iter(self.a.scope["targets"]));self.a.pr=[{"head":{"ref":b,"repo":{"full_name":self.repo}}}]
  with self.assertRaisesRegex(m.Stop,"branch-pr-active"):m.execute(self.repo,manifest(self.repo),self.a,self.g)
  self.assertEqual(self.g.written(),[])
 def test_workflow_guard(self):
  self.a.status="in_progress"
  with self.assertRaisesRegex(m.Stop,"branch-workflow-active"):m.execute(self.repo,manifest(self.repo),self.a,self.g)
  self.assertEqual(self.g.written(),[])
 def test_protected(self):
  self.a.protected=True
  with self.assertRaisesRegex(m.Stop,"api-target-changed-or-protected"):m.execute(self.repo,manifest(self.repo),self.a,self.g)
  self.assertEqual(self.g.written(),[])
 def test_dry_run_refusal(self):
  self.g.dry_failure=True
  with self.assertRaisesRegex(m.Stop,"synthetic-refusal"):m.execute(self.repo,manifest(self.repo),self.a,self.g)
  self.assertEqual(self.g.written(),[])
 def test_wrong_origin(self):
  self.g.origin="https://example.invalid/elsewhere"
  with self.assertRaisesRegex(m.Stop,"wrong-origin"):m.execute(self.repo,manifest(self.repo),self.a,self.g)
  self.assertEqual(self.g.written(),[])
 def test_exact_run_context(self):
  with self.assertRaisesRegex(m.Stop,"wrong-run-context"):m.context({"GITHUB_REF":"refs/heads/main"})
  with self.assertRaisesRegex(m.Stop,"wrong-run-context"):m.context({"GITHUB_REF":"refs/heads/"+m.OP_BRANCH,"GITHUB_EVENT_NAME":"push","GITHUB_RUN_ATTEMPT":"2"})
 def test_manifest_target_cannot_expand(self):
  p=manifest(self.repo);p["scope"]={**p["scope"],"targets":{**p["scope"]["targets"],"feature/foreign":"8"*40}}
  with self.assertRaisesRegex(m.Stop,"scope-changed"):m.execute(self.repo,p,self.a,self.g)
  self.assertEqual(self.g.calls,[])
if __name__=="__main__":unittest.main(verbosity=2)
