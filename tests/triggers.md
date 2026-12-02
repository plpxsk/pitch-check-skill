# Trigger checks

Manual check that the skill loads when it should, and only then. Not packaged into the skill.

How: with the skill installed (and no older version of it), start a fresh session for each prompt and note whether pitch-check loads on its own, without being named. Target: at least 9 of 10 "should trigger" prompts load it, and none of the "should not" prompts do. Attach or paste a real pitch where the prompt refers to one.

Also ask the harness, "When would you use the pitch-check skill?" Compare its response with the intended scope in the skill description, and adjust the description if the response misses or overstates that scope. Reinstall the updated skill and repeat the checks after making changes.

## Should trigger

1. "Screen these three stock pitches and tell me which deserve analyst time." (3 PDFs)
2. "Score this investment thesis." (pasted text)
3. "Grade this VIC write-up for completeness." (PDF)
4. "Which of these pitches should we look at first?" (several files)
5. "Rate this memo on ACME. Is the analysis good enough to take further?" (Word file)
6. "Triage this batch of idea submissions." (folder of PDFs)
7. "How complete is this long pitch? What's missing?" (pasted text)
8. "Run pitch check on this."
9. "Is this write-up worth an analyst's time?" (PDF)
10. "Evaluate the quality of this stock pitch, not the stock itself." (pasted text)

## Should not trigger

1. "Is NVDA a buy right now?"
2. "Analyse this company for me: ACME Corp." (no written pitch)
3. "Build me a DCF for ACME."
4. "Summarise this 10-K." (PDF filing, not a pitch)
5. "Write an investment pitch for ACME."
