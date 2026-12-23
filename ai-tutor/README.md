# Project 1: AI Tutor

Status: idea and design only, no code yet.

An agent on AWS that prepares me for an exam, or any topic: it collects documentation, asks me questions based on those sources and explains what I did not understand.

## How it should work

1. I give the agent an exam or a topic.
2. The agent finds material online and builds a documentation base for it.
3. Code splits the documents into chunks and an embedding model turns them into vectors.
4. The agent reads the exam guide domains from the base and derives the topics.
5. For each topic it retrieves a source it will cite and asks me a question.
6. If my answer is weak or not grounded in the sources, it keeps asking.
7. If I ask for an explanation, it explains briefly from the sources and gives links so I can check.
8. That concept is marked "review again" and saved, and we move on.

## Planned models

| Task | Model |
| --- | --- |
| Simple multiple-choice questions | Amazon Nova Micro |
| Explanations | Amazon Nova Lite |
| Tutoring on hard concepts | Amazon Nova Pro |

## Open question

- How do I measure how hard a concept is from the retrieved sources? The model choice depends on it.
