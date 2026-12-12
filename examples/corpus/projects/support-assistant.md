---
kind: project
title: Support assistant (fictional)
---
# Support assistant

A fictional project: an internal assistant that answers support agents' questions from the
company's help-centre articles.

## How it works

Articles are split into chunks, embedded, and stored in PostgreSQL with pgvector. A question
retrieves the closest chunks with hybrid search (vector similarity plus keyword search), and
a language model writes an answer that cites the chunks it used.

## Cost control

Every model call is logged with its tokens and cost. A daily spend cap stops new questions
once the budget is reached, and the team reviews the cost per answer every week.

## Results

Agents found answers in under a minute instead of five, and the cost stayed below one cent
per answered question.
