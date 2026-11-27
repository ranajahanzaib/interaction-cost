# Labeling

Valid messages are nonempty `user` or `assistant` entries; system and other roles are excluded. Observed user turns include the initial user message. Follow-up is true when at least one later user message exists. The target extractor also counts assistant and total valid messages.

Clarification, reformulation, and multi-step targets use simple weak heuristics and emit confidence fields. They are not ground truth. Single-turn conversations receive unknown (`null`) interpretation targets. No reviewed annotation set, annotator agreement, precision/recall study, or annotation interface is available. Training currently uses only observed user-turn counts and follow-up.
