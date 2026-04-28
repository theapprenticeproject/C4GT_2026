# AI Model for Evaluating 21st Century Skills (Issue #2)

## Project Overview
This module develops a cost-efficient, fine-tuned open-source Vision Language Model (VLM)
to evaluate student-submitted artifacts (drawings, written responses) against rubric-based
frameworks measuring 21st-century skills: creativity, critical thinking, problem-solving, and agency.

**Target cost:** < ₹0.10 per evaluation  
**Replaces:** Gemini-based evaluation pipeline  
**Approach:** Supervised fine-tuning of open-source VLMs (LLaMA-based) using PyTorch

## Project Structure
```text
data/          -> Rubric schemas and labeled artifact datasets
notebooks/     -> EDA, benchmarking, and training experiments
src/           -> Core source code (data utils, evaluator, fine-tuning pipeline)
```

## Getting Started
```bash
pip install -r requirements.txt
```

## Rubric Framework
Skills assessed:
- **Creativity** - originality, expression, divergent thinking
- **Critical Thinking** - analysis, evaluation, logical reasoning
- **Problem Solving** - approach, method, outcome quality
- **Agency** - self-direction, initiative, reflection

## Model Candidates Under Evaluation
| Model | Params | Multimodal | License |
|-------|--------|-----------|---------|
| LLaVA-1.5 | 7B/13B | ✅ | Apache 2.0 |
| InternVL2 | 2B/8B | ✅ | MIT |
| Qwen2-VL | 2B/7B | ✅ | Apache 2.0 |
| PaliGemma | 3B | ✅ | Gemma License |

## Milestones
- [ ] Dataset preparation and schema design
- [ ] Model benchmarking (zero-shot performance)
- [ ] Fine-tuning pipeline setup
- [ ] Cost-efficiency analysis
- [ ] Benchmark against Gemini and human evaluators
