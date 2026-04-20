# Multi-Agent Building Prototype

Goal:
Build a very simple multi-agent prototype that takes an input like:

"3-bed apartment, 2 floors"

and outputs a building layout as JSON.

Scope:
- simple prototype only
- residential only
- rectangular rooms only
- no UI
- output is JSON
- use Python
- use 5 agents:
  - coordinator
  - spatial layout
  - structure/walls
  - mep
  - validator

Prototype requirements:
- deterministic and simple
- avoid overengineering
- support a few example prompts

Project structure:
- `main.py` prints the final JSON only
- `src/building_layout/schemas.py` contains the Pydantic models
- `src/building_layout/agents/` contains the 5 agent steps
- `src/building_layout/pipeline.py` runs the end-to-end flow
- `data/component_library.json` is a tiny component catalog
- `samples/sample_input.txt` and `samples/sample_output.json` show one pipeline path

Run:
```bash
.venv/bin/python main.py
.venv/bin/python main.py "2-bed townhouse, 2 floors"
```
