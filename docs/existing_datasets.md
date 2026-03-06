# Existing GUI Agent Datasets

## Dataset A: Android In The Wild (AITW)
- Source: https://github.com/google-research/google-research/tree/master/android_in_the_wild
- Modality: Android screenshots, action trajectories, natural language instructions
- Typical format: screenshot + step action labels (tap/swipe/text)
- Notes: strong bootstrap candidate for Android action grounding
- License: Check upstream repository terms before redistribution

## Dataset B: Rico
- Source: http://interactionmining.org/rico
- Modality: Android UI screens + view hierarchy metadata
- Typical format: screen images + UI tree/XML annotations
- Notes: great for UI structure priors and element grounding
- License: Academic use terms; verify redistribution constraints

## Dataset C: ScreenSpot
- Primary source: https://huggingface.co/datasets/rootsautomation/ScreenSpot
- Mirror source: https://github.com/likaixin2000/ScreenSpot-Pro-GUI-Grounding
- Modality: visual grounding benchmark on UI screenshots
- Typical format: prompt + screenshot + target location/bbox
- Notes: useful for click-point localization evaluation
- License: Check upstream repository terms and data usage limits

## Suggested MVP Bootstrap
1. Use ScreenSpot-style records for early grounding tests.
2. Add AITW-like trajectories for action format alignment.
3. Add Rico-derived UI priors only after schema is stable.
