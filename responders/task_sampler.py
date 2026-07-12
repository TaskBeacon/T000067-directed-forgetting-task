from __future__ import annotations
from dataclasses import dataclass
from typing import Any
from psyflow.sim.contracts import Action,Feedback,Observation,SessionInfo
@dataclass
class TaskSamplerResponder:
 continue_key:str="space";remember_hit_rate:float=.9;forget_hit_rate:float=.7;correct_rejection_rate:float=.85;rt_s:float=.35
 def __post_init__(self):self.rng:Any=None
 def start_session(self,session:SessionInfo,rng:Any):self.rng=rng
 def on_feedback(self,fb:Feedback):return None
 def end_session(self):self.rng=None
 def act(self,obs:Observation):
  keys=[str(k) for k in (obs.valid_keys or [])]
  if not keys:return Action(key=None,rt_s=None)
  f=dict(getattr(obs,"task_factors",{}) or {});stage=str(f.get("stage",getattr(obs,"phase","")))
  if stage in {"instruction","test_instruction","good_bye"}:return Action(key=self.continue_key if self.continue_key in keys else keys[0],rt_s=.05)
  if stage!="recognition_word":return Action(key=None,rt_s=None)
  d=float(self.rng.random()) if hasattr(self.rng,"random") else .5
  if f.get("is_old"):rate=self.remember_hit_rate if f.get("memory_cue")=="remember" else self.forget_hit_rate;key="f" if d<rate else "j"
  else:key="j" if d<self.correct_rejection_rate else "f"
  return Action(key=key,rt_s=self.rt_s)

