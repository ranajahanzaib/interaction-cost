# Features

The versioned feature schema is defined in `src/interactioncost/features.py` and shared by training and inference. It currently includes character/word/sentence/paragraph counts, average lengths, lexical diversity, punctuation, question marks, markdown structure, URLs, and transparent lexicon counts for constraints, prohibitions, formats, time/quantity, conditionals, sequential words, and pronouns.

These are language-sensitive heuristics. Language detection is a rudimentary ASCII check, not a language-identification model. Domain tags are keyword rules. No semantic embeddings, learned domain model, feature scaling, feature importance evaluation, or language-specific validation is implemented. The registry is not yet persisted as a versioned artifact beyond the code schema version.
