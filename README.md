# RM Copilot

Prepares an insurance Relationship Manager for a customer call: a sourced
brief, ranked next best actions and a follow-up message the RM must approve.

## How it works

1. Rules find facts (renewals, lapsed cover, overdue promises, open
   complaints) and the actions they allow. An open complaint blocks selling.
2. The LLM ranks those actions using the call notes and writes the brief. It
   can also flag a complaint nobody logged, which blocks selling too.
3. Code drops brief lines with unknown sources or numbers not in the source.
4. LangGraph pauses until the RM approves, edits or rejects the draft.
5. Edits and rejections become style lessons used in that RM's next drafts.

## Run

    pip install -r requirements.txt
    copy .env.example .env      # add your key, or set MOCK=1
    python scripts/make_data.py
    python -m pytest
    python -m app.evaluate dev
    python -m app.evaluate test
    python -m app.evaluate_memory
    streamlit run ui.py

## Evaluation

40 synthetic customers: 24 for tuning, 16 held out. The LLM is compared with a
rules-only baseline. Results are saved in results/.

## Limitations

- Customers and labels are synthetic and written by the project's authors.
- The brief check covers sources and numbers, not every possible wrong claim.
- Paused calls are kept in memory and lost on restart. Sending is simulated.

Built with AI assistance.
