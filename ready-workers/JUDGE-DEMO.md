# Judge walkthrough · Ready Workers · Track 01

1. Open the importer on the machine hosting the local lab. Select **Use sample CSV** or upload example.csv. Four amounts become ordered integer cents. Select one of three dependency scenarios and choose **Import batch**. The service chooses the arm through Flagsmith. Inspect the actual receipt, the 1,000 ms deadline, and any partial output.
2. Read the live ledger by scenario and policy. An early failure is a short latency and an unsuccessful batch. Its time should never be interpreted as a fast successful import.
3. Use **Flagsmith results**. Sign in to the local Flagsmith installation as judge@example.invalid. The startup script identifies the local file containing the generated password. Open CSV imports → Simulation → Experiments → Ready Workers if the sign-in redirects to the project list.
4. Confirm the running experiment, worker_admission flag, 50/50 configuration and batch_correct primary occurrence metric. Click **Refresh** in Results. The upstream product computes and caches results; it can rate-limit repeat refreshes. Inspect both the Analysis and Exposures sections.
5. Compare the retained 180-episode snapshot with the app ledger. These are ordinary HTTP imports with scripted dependency timing. The production frequency of these scenarios is unknown. The earlier 36-episode run and the later demonstration import have separate records.

## Silent video script

| Time | Screen and point |
|---|---|
| 0:00–0:24 | Open the importer and load a real CSV. One cold worker must commit the entire correct output within one second. |
| 0:24–0:50 | Select document unavailable, remote healthy. Submit. Read the assigned policy, cents output and actual deadline receipt. This single walkthrough import happened after the fixed campaign. |
| 0:50–1:08 | Inspect the live app ledger, separated by scenario. Holding costs time when remote fallback already works. |
| 1:08–1:34 | Follow the native results link. Inspect the hypothesis, the real flag, the occurrence event, and equal configured allocation. |
| 1:34–2:08 | Read the frozen native snapshot of 180 episodes. Control completed 64/93 and hold completed 87/87. The 45.3% lift is relative for the scripted mixture. |
| 2:08–2:30 | Show the native conversion and enrollment panels. Recovery accounts for the difference. Both controls completed every batch. |

## Rules check

The organizers allow simulated traffic for Track 01 and require a public GitHub repo, a README explaining setup and Flagsmith usage, and a short video of the working project. AI-assisted code must be understood and explainable by the team. The project, technical evidence and video are provided for one team entry. Registration, team eligibility, and submission are organizer-side actions. The stated deadline is November 29, 2026 at 8 p.m. IST. [Rules](https://www.wemakedevs.org/hackathons/flagsmith/rules) · [Judging and Track 01](https://www.wemakedevs.org/hackathons/flagsmith#judging) · [Resources](https://www.wemakedevs.org/hackathons/flagsmith/resources)
