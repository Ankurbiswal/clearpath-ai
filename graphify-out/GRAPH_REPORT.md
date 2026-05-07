# Graph Report - .  (2026-04-16)

## Corpus Check
- 8 files · ~11,260 words
- Verdict: corpus is large enough that graph structure adds value.

## Summary
- 89 nodes · 142 edges · 14 communities detected
- Extraction: 91% EXTRACTED · 9% INFERRED · 0% AMBIGUOUS · INFERRED: 13 edges (avg confidence: 0.8)
- Token cost: 0 input · 0 output

## Community Hubs (Navigation)
- [[_COMMUNITY_Community 0|Community 0]]
- [[_COMMUNITY_Community 1|Community 1]]
- [[_COMMUNITY_Community 2|Community 2]]
- [[_COMMUNITY_Community 3|Community 3]]
- [[_COMMUNITY_Community 4|Community 4]]
- [[_COMMUNITY_Community 5|Community 5]]
- [[_COMMUNITY_Community 6|Community 6]]
- [[_COMMUNITY_Community 7|Community 7]]
- [[_COMMUNITY_Community 8|Community 8]]
- [[_COMMUNITY_Community 9|Community 9]]
- [[_COMMUNITY_Community 10|Community 10]]
- [[_COMMUNITY_Community 11|Community 11]]
- [[_COMMUNITY_Community 12|Community 12]]
- [[_COMMUNITY_Community 13|Community 13]]

## God Nodes (most connected - your core abstractions)
1. `borrower_tab()` - 18 edges
2. `score_borrower()` - 9 edges
3. `dashboard_tab()` - 8 edges
4. `render_profile_card()` - 7 edges
5. `main()` - 6 edges
6. `load_artifacts()` - 6 edges
7. `explain_score()` - 6 edges
8. `_rule_raw_score()` - 5 edges
9. `_init_calibration_points()` - 5 edges
10. `_parse_json()` - 4 edges

## Surprising Connections (you probably didn't know these)
- `borrower_tab()` --calls--> `run_agent()`  [INFERRED]
  app.py → agent.py
- `borrower_tab()` --calls--> `run_agent_streaming()`  [INFERRED]
  app.py → agent.py
- `ensure_model_loaded()` --calls--> `load_artifacts()`  [INFERRED]
  app.py → credit_model.py
- `borrower_tab()` --calls--> `score_borrower()`  [INFERRED]
  app.py → credit_model.py
- `borrower_tab()` --calls--> `explain_score()`  [INFERRED]
  app.py → credit_model.py

## Communities

### Community 0 - "Community 0"
Cohesion: 0.12
Nodes (16): check_feasibility(), check_feature_correlation(), estimate_timeline(), explain_score_tool(), generate_roadmap(), Simulate multiple feature changes and return aggregate impact.          Args:, Score borrower JSON and return score metrics.          Args:         borrower_da, Calculate mathematical correlation between two dataset features.          Args: (+8 more)

### Community 1 - "Community 1"
Cohesion: 0.19
Nodes (13): AgentState, build_graph(), call_llm_with_retry(), get_all_api_keys(), initialize_node(), output_node(), _parse_json(), Load all available API keys from .env (+5 more)

### Community 2 - "Community 2"
Cohesion: 0.25
Nodes (14): _build_row(), _ensure_file(), explain_score(), _init_calibration_points(), load_artifacts(), _map_raw_to_credit_score(), Initialize a monotonic mapping so named test profiles land in bands., Map raw risk score to 300-900 using monotonic piecewise interpolation. (+6 more)

### Community 3 - "Community 3"
Cohesion: 0.43
Nodes (7): color_class_dti(), color_class_score(), color_class_util(), _derive_business_info(), Derive a human-readable business tag from borrower_name field., render_assessment_bar(), render_profile_card()

### Community 4 - "Community 4"
Cohesion: 0.25
Nodes (8): borrower_tab(), _extract_actions_and_days(), Parse agent result to get a list of action strings and estimated days.     Best, render_nopath_card(), render_outcome_banner(), render_score_journey(), render_shap_bars(), render_standby_terminal()

### Community 5 - "Community 5"
Cohesion: 0.33
Nodes (6): dashboard_tab(), format_inr(), load_profiles(), Format a number as Indian Rupees., to_model_input(), get_threshold()

### Community 6 - "Community 6"
Cohesion: 0.67
Nodes (5): _clip(), create_test_profiles(), generate_synthetic_data(), _internal_score(), save_data()

### Community 7 - "Community 7"
Cohesion: 0.4
Nodes (5): ensure_model_loaded(), main(), Warm up model artifacts at startup., render_page_header(), render_top_bar()

### Community 8 - "Community 8"
Cohesion: 1.0
Nodes (2): Build terminal HTML from a list of {cls, prefix, content, ts} dicts., render_terminal_lines()

### Community 9 - "Community 9"
Cohesion: 1.0
Nodes (2): Render a vertical timeline of actions derived from the agent result., render_timeline_actions()

### Community 10 - "Community 10"
Cohesion: 1.0
Nodes (2): Elapsed timestamp string., ts()

### Community 11 - "Community 11"
Cohesion: 1.0
Nodes (0): 

### Community 12 - "Community 12"
Cohesion: 1.0
Nodes (0): 

### Community 13 - "Community 13"
Cohesion: 1.0
Nodes (0): 

## Knowledge Gaps
- **20 isolated node(s):** `Load all available API keys from .env`, `Smart LLM calling with automatic key rotation.          Priority order:     1`, `Format a number as Indian Rupees.`, `Elapsed timestamp string.`, `Derive a human-readable business tag from borrower_name field.` (+15 more)
  These have ≤1 connection - possible missing edges or undocumented components.
- **Thin community `Community 8`** (2 nodes): `Build terminal HTML from a list of {cls, prefix, content, ts} dicts.`, `render_terminal_lines()`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.
- **Thin community `Community 9`** (2 nodes): `Render a vertical timeline of actions derived from the agent result.`, `render_timeline_actions()`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.
- **Thin community `Community 10`** (2 nodes): `Elapsed timestamp string.`, `ts()`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.
- **Thin community `Community 11`** (1 nodes): `debug_scores.py`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.
- **Thin community `Community 12`** (1 nodes): `scratch.py`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.
- **Thin community `Community 13`** (1 nodes): `update_svgs.py`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `borrower_tab()` connect `Community 4` to `Community 1`, `Community 2`, `Community 3`, `Community 5`, `Community 7`, `Community 9`?**
  _High betweenness centrality (0.423) - this node is a cross-community bridge._
- **Why does `score_borrower()` connect `Community 2` to `Community 0`, `Community 4`, `Community 5`?**
  _High betweenness centrality (0.294) - this node is a cross-community bridge._
- **Why does `run_agent()` connect `Community 1` to `Community 4`?**
  _High betweenness centrality (0.110) - this node is a cross-community bridge._
- **Are the 5 inferred relationships involving `borrower_tab()` (e.g. with `score_borrower()` and `explain_score()`) actually correct?**
  _`borrower_tab()` has 5 INFERRED edges - model-reasoned connections that need verification._
- **Are the 5 inferred relationships involving `score_borrower()` (e.g. with `borrower_tab()` and `dashboard_tab()`) actually correct?**
  _`score_borrower()` has 5 INFERRED edges - model-reasoned connections that need verification._
- **Are the 3 inferred relationships involving `dashboard_tab()` (e.g. with `get_threshold()` and `score_borrower()`) actually correct?**
  _`dashboard_tab()` has 3 INFERRED edges - model-reasoned connections that need verification._
- **What connects `Load all available API keys from .env`, `Smart LLM calling with automatic key rotation.          Priority order:     1`, `Format a number as Indian Rupees.` to the rest of the system?**
  _20 weakly-connected nodes found - possible documentation gaps or missing edges._