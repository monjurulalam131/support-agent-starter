# Final report outline (about 8-10 pages)

1. **Introduction** — the problem and goal (reuse your proposal's Introduction + Problem Statement).
2. **Related work** — ReAct, Toolformer, RAG, tau-bench (reuse the proposal paragraph; add 2-3 more if you can).
3. **System design** — architecture figure (customer -> agent -> 4 tools -> database/FAQ), tool table, system prompt rules, escalation rules.
4. **Implementation** — language, model used, libraries, how a message flows through `run_agent`.
5. **Dataset and test set** — the 15 mock orders, the FAQ, the 43+ test queries by category (table of counts).
6. **Experiments** — baseline vs agent, metrics definitions, how you checked answers (keywords + manual rating).
7. **Results** — table: baseline vs agent (answer accuracy, tool accuracy, escalation precision/recall, tokens, seconds); per-category results; before/after prompt improvement.
8. **Error analysis** — 5-8 real failure examples (query, what the agent did, why, how you fixed it or why not).
9. **Limitations** — synthetic data, small test set, one model, keyword-based checking, baseline cannot escalate, self-rated helpfulness.
10. **Conclusion and future work** — what worked; multi-agent version, real shop data, Bangla support, user study.
11. **References**.

Appendix: system prompt, example conversations with tool calls, link to code.
