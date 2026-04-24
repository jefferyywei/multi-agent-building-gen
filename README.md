# Multi-Agent Building Prototype

A small Python prototype that turns prompts like `"3-bed apartment, 2 floors"` into validated JSON.

Scope:
- residential apartment or townhouse layouts only
- rectangular room placement only
- no frontend
- no complex geometry libraries
- deterministic fallback path for every LLM-enabled step

## Architecture

The pipeline is intentionally simple:

1. `coordinator`
2. `layout`
3. `structure`
4. `mep`
5. `component_selector`
6. `validator`

The default mode is fully rule-based. LLM mode is optional and only uses local Ollama calls for:
- parsing the prompt into a building brief
- choosing a room program and adjacencies
- breaking ties during component selection

If Ollama fails, the pipeline falls back to deterministic logic and still prints JSON.

## Project Structure

- `main.py`: CLI entry point, prints JSON only
- `src/building_layout/schemas.py`: Pydantic models
- `src/building_layout/pipeline.py`: end-to-end pipeline runner
- `src/building_layout/ollama_client.py`: local Ollama wrapper
- `src/building_layout/components.py`: component catalog loader and retriever
- `src/building_layout/agents/`: pipeline agents
- `data/component_library.json`: prototype component catalog
- `samples/sample_input.txt`: sample prompt
- `samples/sample_output.json`: sample pipeline output

## Run

Rule-based mode:

```bash
python main.py
python main.py "3-bed apartment, 2 floors"
```

LLM mode with Ollama:

```bash
python main.py "3-bed apartment, 2 floors" --use-llm
python main.py "3-bed apartment, 2 floors" --use-llm --model llama3.1
```

Notes:
- `--use-llm` enables Ollama-backed agents
- `--model` sets `OLLAMA_MODEL`
- if Ollama is unavailable or returns bad JSON, the rule-based fallback is used

## Example Output

Example command:

```bash
python main.py "3-bed apartment, 2 floors"
```

Example output excerpt:

```json
{
  "request": {
    "prompt": "3-bed apartment, 2 floors",
    "building_type": "apartment",
    "bedrooms": 3,
    "floors": 2
  },
  "layout": {
    "footprint_width": 14.0,
    "footprint_depth": 10.0
  },
  "validation": {
    "valid": true,
    "issues": []
  }
}
```
