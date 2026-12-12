# Directed Forgetting Task Logic Audit
## 1. Paradigm Intent
Measure intentional forgetting as lower recognition for forget-cued than remember-cued items.
## 2. Block/Trial Workflow
Study: fixation 0.5 s, word 2 s, remember/forget cue 2 s. Test: 60 old plus 60 new words, 3 s each.
## 3. Condition Semantics
Thirty `remember`, thirty `forget`, and recognition old/new.
## 4. Response and Scoring Rules
No study response. At test F=old/J=new for every item. Score hits by prior cue, false alarms, and remember-minus-forget hit rate. The current implementation counts timeouts separately and uses answered probes in the rate denominators. If either cue has no answers, the difference is undefined.
## 5. Stimulus Layout Plan
All words and cues centered separately; remember teal and forget coral.
## 6. Trigger Plan
Distinct fixation, study word, R/F cue, old/new item, response, and timeout triggers.
## 7. Architecture Decisions (Auditability)
PsyFlow owns IDs, timing, responses, triggers, context, and persistence. Item planning is task-local for cue and old/new linkage. Both ports use the same 32-bit hash of plan_seed with study or test, followed by the Python shuffle algorithm.
## 8. Inference Log
Fixed visual durations use common item-method conventions; exact durations vary across cited studies.
