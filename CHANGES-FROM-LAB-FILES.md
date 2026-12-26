# Changes from the author's working files

This folder was made from the author's working folder ("the lab") on 2026-12-23. Every file that is not listed on this page is byte-identical to its lab original (compare with the sha256 values in `MANIFEST.sha256`; for the files of `earlier-pack/` the manifest of that folder holds the same hashes). Nothing was added to the evidence: no output file was edited by hand, and no number in a result file was changed.

## 1. Files that are not included

Compiled programs (their sha256 values are quoted in many logs; a rebuild differs from the author's program only in the linker timestamp and checksum, see `README.md`, Level C):

| file in the lab | bytes | sha256 | note |
|---|---|---|---|
| `task1/eden_record_bound15_lilypad.exe` | 3223931 | 1aac6888e5d970fe04c82eee0791b0ffc2d457a001c0eac4a5bdd29efcffe2eb | compiled program |
| `task1/oracle/oracle_small.exe` | 3151889 | 247c301ccd573b805e0d47daafbb9380598ad4f06f6be3785ba6e9b16759bb30 | compiled program |
| `task2/hunt_22.exe` | 3031961 | 4693d2721a5c97d2d6fc887cfc300c950cec41ab9e1e0cffbd9fb7e1ddaa2256 | compiled program |
| `task3-double-lilypad/eden_record_bound_double_lilypad.exe` | 3259390 | c9afb015bf3076e9d580b377db65b4cb7282ac84f429839e270523af3207b3aa | compiled program |

Raw output of the three differential-test batches of the 15-instruction step (`task1/difftest/difftest.py` regenerates them from its seeds; `task1/run_all_final.sh` calls it after `task1/oracle/oracle_small.exe` is built; batch 1 was re-run once by an analyst with identical statistics, batches 2 and 3 were not re-run; the summaries `DIFFTEST-RESULT-*.txt` and `task1/final/07-`, `08-`, `10-` are included). A byte-level search of these files found nothing private; they were left out for size only.

| folder | files | bytes |
|---|---|---|
| `task1/difftest/run1/` | 21 | 43255320 |
| `task1/difftest/run2-tall/` | 21 | 63670322 |
| `task1/difftest/run3-forms/` | 18 | 44481984 |

## 2. Renamed

* The lab's `README.md` is `LAB-REPORT.md` here (the new front page is `README.md`).

## 3. Absolute paths and a time-zone abbreviation replaced (23 files)

The lab's absolute working-folder paths (they contained the name of the author's machine account) were replaced:

* in 20 stored command lines / merged outputs / plan files of the two rehearsals under `task3-double-lilypad/prep/rehearsal/` and `prep/rehearsal-v2/`: the absolute path of the working folder became the placeholder `<task3-double-lilypad>` (the same placeholder that `verify_real_run.py` already uses for the verifier outputs of `real16/`); the JSON files stay valid and the `out_sha256` values inside the slice meta files still match the unchanged slice outputs;
* in `task3-double-lilypad/prep/final/18-INDEPENDENT-VERIFIER-nh8.txt`, line 1: the absolute run-folder path became `<task3-double-lilypad>` (backslash form, as in `real16/*/INDEPENDENT-VERIFIER.txt`);
* in `task1/difftest/mutcheck.py`, line 12: a hard-coded scratch folder is now taken from the environment variable `MUTCHECK_SCRATCH` (default `./mutcheck_scratch`). This is a code change; the script was not re-run.
* in `task2/run_full.log`, line 81: the 3-letter time-zone abbreviation of the machine was removed from one date stamp.

No file that is pinned by a hash (both solver sources, the 30 slice outputs, the earlier pack's nine pinned files) was touched. The stored plans of the two rehearsals are no longer byte-identical to the originals; `check_rehearsal16.py` gives the same output on them (Level A checks this).

## 4. Wording and file edits (the table of section 6 lists 35 files: the 23 above, the files edited in this section, and `earlier-pack/MANIFEST.sha256`)

* Sentences that were only true in the lab were rewritten or removed: "nothing published" / "lab only", "the owner's word", references to a private hand-over folder and its numbered files, a reference to a private tool journal, internal folder names, "this PC". `LAB-REPORT.md` has a banner added under its title (it also says which statements of the earlier step are superseded).
* `RESULT-16.md` and `PREP-REPORT.md` are written by `make_result_report.py` and `make_prep_report.py`. The same edits were made in both the generated files and the generators, and Level A regenerates both from the saved raw files (after deleting the shipped copy in a temporary folder) and requires byte equality. The "How to repeat" paragraph of `RESULT-16.md` was rewritten for this folder (the old paragraph named files and a folder that do not exist here), and one sentence about the order of events (the `main` run and the rehearsal) was made unambiguous.
* `task1/PROOF-SKETCH.md`: two references that would have broken after the renames; one sentence corrected (it said the 13- and 14-instruction counts, including candidates, equal the earlier pack's; for 13 instructions the earlier pack counts 12 first-hit candidates and this program 0, so the sentence now says so); "independent implementation" became "separate code base of the same method"; three mentions of the "task text" (a document that is not in this folder) were made self-contained.
* `LAB-REPORT.md` (the lab's README): "Why the program can be believed" became "Evidence collected for the program (not a proof of correctness ...)"; "Two independent reviewers" became "Two separate AI reviewers (same model family as the author)"; "independent implementation" became "separate code base of the same method"; other wording as in the first bullet.
* `task3-double-lilypad/REVIEW-V3.md`: three "hand-over" references reworded; the sentence "Privacy: clean." now says that it covered the copy sent for outside reading, not this folder. `task3-double-lilypad/LEMMAS-V3.md`: one first-person sentence and one reference ("the first note") made explicit. `notes/REVIEW.md`: one sentence about a private tool journal, and the word "Independent" in its title (now "Separate AI attack").
* `task3-double-lilypad/run_16.py`: a comment line about the lab's authorisation was removed, and a comment was made accurate (re-merging the saved runs works only with the byte-identical program). No code line was changed.

Not edited, on purpose: statements that are inaccurate but historical are listed in `README.md` ("Known slips in the lab texts"); the files of `earlier-pack/` (including its README, which still says `15 <= L_min <= 23` and mentions the earlier research pack by its project name) are the sealed originals, except that `earlier-pack/MANIFEST.sha256` has one added line for `replay_60bit.py`.

## 5. Files added

`README.md` (front page), `CHANGES-FROM-LAB-FILES.md` (this file), `LICENSE` (MIT, copyright line with the author's GitHub handle), `.gitattributes`, `MANIFEST.sha256`, `verify_saved_evidence.py` (Level A: reads this folder, writes only in a temporary copy that it deletes) and `replay_quick.py` (Level B: writes only under an output folder outside this folder). Both were tested and then checked by separate AI reviewers; their findings were fixed before release.

## 6. sha256 of every changed file (lab version before, package version after)

| package file | what changed | lab sha256 | package sha256 |
|---|---|---|---|
| `LAB-REPORT.md` | wording: internal project word; banner added; wording: lab-state sentence; wording: internal folder name, lab-state sentence; wording: this PC; wording: lab term; wording: self-contained; wording: made exact; wording: omitted folders; wording: heading sounded like a conclusion; wording: 'independent' | 266d60fdfef7551006c852a989481eed80d003870ca974d9c519e8ca79eaf3a0 | ea579098aa1786f11a36f6b38b23530a04413cf441f7de70fa3e3f7b9ca0d330 |
| `earlier-pack/MANIFEST.sha256` | one added line for replay_60bit.py (taken from the HASHLIST-FIX copy of the earlier pack) | 76fcda3276da91dac98bba6352cf6022d2c4c3c16261dbac44b0b733ec3bf0ba | 9eca88892c11fd4086c92114934013ccc999a525220cf4e8df797db421b1dc86 |
| `notes/REVIEW.md` | wording: private tool artifact; wording: 'independent' | bcb9957b7ed8eb0a92da5c79a5fdffb52a081e3baf44a6625318b9751e8044da | 528d04f7ba107d709022efeb1c79fca070b50924b8f06151eee2e6171fe09777 |
| `task1/PROOF-SKETCH.md` | wording: reference to the earlier pack; wording: renamed file; wording: correction of an overstated equality; wording: self-contained | defcf3781653f108e58777c36fd7460ca9d6553c76a33c198e5e99246f5804f9 | 81764c10706e8ec4facd993879094effe169488e9e56958bdcd8191761e59ed0 |
| `task1/difftest/mutcheck.py` | scrub R3 | 2f932b37656ad5776105abd33029ff2435fa260bac11bd8ad513afd7bd7e50bd | 84126f34205349d1ab7c656644ffbc9d416eb2a7f118564716cba3cec3264e7d |
| `task1/oracle/README.txt` | wording: internal folder name; wording: this PC | b94c8f5c698f97199d2ad3e274e6973afd75316ed09c4ad4eb564e56e69990aa | 34d7674ba4e95336a27b95892e82d9022487852b006455e342806f0935b6528b |
| `task2/run_full.log` | scrub R4 | 6efdd8c59178529ea49dd34fdbc863237b314b9ef664f9cf64a0912d5d5ab0d3 | e21fd99bec6fbca2e73d04b0fa17086c0f1fa88494baa3399d81e667187640cb |
| `task3-double-lilypad/LEMMAS-V3.md` | wording: first person; wording: reference; title line updated on 2026-12-25 (see section 7) | 62f34184b32fd1e9527cc1233ba24238f9da7adeaf34b2a3c4b8f17a1ad719aa | 26dde1575fd09088e4204c9025a71592a327861b18db30cef91782b29647c7ef |
| `task3-double-lilypad/PREP-REPORT.md` | wording: lab-only authorisation sentence; wording: lab-state sentence | e0de8b0d3322cd170af39faf21f09ce99b93888e6fb7634fb06bd040237b0e78 | f2a7b81b102a7a50976d4f2cda14bd3a91c5c1e48427efaf37bf156ee4e7f110 |
| `task3-double-lilypad/RESULT-16.md` | wording: lab-state sentence; wording: 'independent'; wording: a parenthetical about the S1 bound was wrong and is corrected; wording: hand-over folder; wording: order of events made clear; wording: how to repeat (package layout) | ac6259efa0610b773162d89b211f9fbf400fdd6cc86e3fddcc45c3cd36560a29 | 99fe48698d730e5e1e538613260173ea053144518d06408c0d5e508c41a49768 |
| `task3-double-lilypad/REVIEW-V3.md` | wording: hand-over copies; wording: privacy statement scope; wording: hand-over files | d7b1f5c508761bd8b9c1a371781a6790d80d696d45e2cfe1e5cbaa3e071ea3ba | f432f9911450065bc9d9670c300973b9022cfbc8709c9c329ac2c5b0977dec2f |
| `task3-double-lilypad/make_prep_report.py` | wording: lab-only authorisation sentence; wording: lab-state sentence | 96989976528a2b13d7c7d9b0af3971839781695625f9e72b949171674254617f | 45c2276e4cf6a223d1a5e34f851e05c0901777c8e2faef4d664e8214a593787d |
| `task3-double-lilypad/make_result_report.py` | wording: lab-state sentence; wording: 'independent'; wording: a parenthetical about the S1 bound was wrong and is corrected; wording: hand-over folder; wording: order of events made clear; wording: how to repeat (package layout) | 6a903e50fc2cb8be2ac48feff06073cf9cae719716335a878b64d0b9df008e6d | bed2fd5b0b8cfaa3725e9843d8d28409b6a6cfd18d99fb82635207e27008eac1 |
| `task3-double-lilypad/prep/final/18-INDEPENDENT-VERIFIER-nh8.txt` | scrub R2 | a8eb0d41786597db28913a5456f7ee5a66bd96fc443dba1a5f2d543d1ed2ab39 | be3eca3fca2ca1c45c41a713899882fc35a0f16afc6fe322c6e72b8136b9d57e |
| `task3-double-lilypad/prep/rehearsal-v2/p9_path2a.txt` | scrub R1 | 818f0f7a58421bf0376eb04920f460c341e6765acad7131edfc87f958082af0c | 197327df79e2d0d4b01d8e4cd37289ec1921d423746bedf38e280c3485ebf977 |
| `task3-double-lilypad/prep/rehearsal-v2/p9_path2a/MERGED.previous.txt` | scrub R1 | 972beefbae1266f26e89fed6e109382d9a31c9116d65887aee7484813154f16d | e2a288f19bd91411823c37af56c3afc578a38e0f41d6262e1d83662d14abf59f |
| `task3-double-lilypad/prep/rehearsal-v2/p9_path2a/MERGED.txt` | scrub R1 | 972beefbae1266f26e89fed6e109382d9a31c9116d65887aee7484813154f16d | e2a288f19bd91411823c37af56c3afc578a38e0f41d6262e1d83662d14abf59f |
| `task3-double-lilypad/prep/rehearsal-v2/p9_path2a/plan.json` | scrub R1 | 929d73bd57c8ed0a191113e85d210756d5e1c8962749acc2f034ef84428f74aa | 3f3cc76b7d2d28629354be6473325a875e2159141a6f6548500e98eddd7f59d4 |
| `task3-double-lilypad/prep/rehearsal-v2/p9_path2a/slice_000.meta.json` | scrub R1 | 2ce5127b7a2a62d83a4cceff6a383ffdc74686a7e47be650b01729841c735339 | 06d2e409417b372f7a65337d9bf9ab861f7878ef27c783e850b2706e612ecdbf |
| `task3-double-lilypad/prep/rehearsal-v2/p9m_path2a.txt` | scrub R1 | 018c6cfe04140b98ef45686c9865e8856a2092cd3ed8566d740c7bac7c81187a | e0b099be7143beb35f5a049540de8c5c493a7c7ab0a6590bfc52d69921f7bb90 |
| `task3-double-lilypad/prep/rehearsal-v2/p9m_path2a/MERGED.txt` | scrub R1 | 68f11b51a0474d958bc3296023125e1477da6644911f0d6beb921ca61cc6c04f | fc2575ecd6f9ad9f071ae042615681407ca987ec6315d15366872f196da13f35 |
| `task3-double-lilypad/prep/rehearsal-v2/p9m_path2a/plan.json` | scrub R1 | 0b1da8a5931485b81273c7aba036e6200ee48ffb26eeb203fd25dffd9ecf74e6 | 660f6cf60520d804d4dbffcbb1e3bf7d83b5110dd53b69566b7d76bfd64e313f |
| `task3-double-lilypad/prep/rehearsal-v2/p9m_path2a/slice_000.meta.json` | scrub R1 | 55da0123670e6a366ae7bc1e48aff6a70b3eabbca4d612cca9b3fda2ecf06517 | 6cf145a5a7162b593ac616cb0eee71b1fe9fedae6da6712702b20fa002e1916a |
| `task3-double-lilypad/prep/rehearsal-v2/p9m_path2a/slice_001.meta.json` | scrub R1 | 3beeb5e83fa5c261551ad0e44faeef84da841490538f92add282e16df94b39c9 | 4e50cb854310402498271697f2c2dc9ac57ec1a821326d3eefd258f10cc88a10 |
| `task3-double-lilypad/prep/rehearsal-v2/p9m_path2a/slice_002.meta.json` | scrub R1 | 386da340b3275901dde6102a8f01759e65e4331ecd2d45e8fc5a39967002c078 | dd6864d16688f743f03f0bb35f0fe163c429143fad59e6b0fddcef48e9fbec1f |
| `task3-double-lilypad/prep/rehearsal-v2/p9m_path2a/slice_003.meta.json` | scrub R1 | 0948424aeed2166108085276092dac27dd976c23cb3ed7b3e4deb6c1063c1613 | cee5547038d365287613886616edb6afe1bd40a14d6e9844491bb3ba1a82965c |
| `task3-double-lilypad/prep/rehearsal-v2/p9m_path2a/slice_004.meta.json` | scrub R1 | 395bcd7c23b98ffdf718258be392415295bbd91622787976f7ba57d1dc829dcb | 0940e569da0d4bba7ea6040ded8d2de5fea7a45da61c4afe9864c722b752dbf9 |
| `task3-double-lilypad/prep/rehearsal-v2/p9m_path2a/slice_005.meta.json` | scrub R1 | bac3a74be7dc1c44bfe0e41ab03126d145d5800e676cbd8766bd532cc8170fa3 | bc3fc637857c2713db17b7162b1ffe38a5e02556f99d0d5e127e832e953c930f |
| `task3-double-lilypad/prep/rehearsal/p9_path2a.txt` | scrub R1 | 3345ca01f7a49d81ee5482141734091574bbbee54c99a996532ffc90aebc35ad | 3c730f139f9af77d51763c70c81bf76c6685c40a3153aa42324e4196393da4b5 |
| `task3-double-lilypad/prep/rehearsal/p9_path2a/MERGED.txt` | scrub R1 | 972beefbae1266f26e89fed6e109382d9a31c9116d65887aee7484813154f16d | e2a288f19bd91411823c37af56c3afc578a38e0f41d6262e1d83662d14abf59f |
| `task3-double-lilypad/prep/rehearsal/p9_path2a/plan.json` | scrub R1 | 0c4455d9297a7e8a770689f406ac80141d52f0fb27bea5613072d2eab516b6db | a1b8f99f725940bcac1efbb62e4a6623b7bcb692d68f1c6cb18531fedb70f98c |
| `task3-double-lilypad/prep/rehearsal/p9m_path2a.txt` | scrub R1 | 3be0d3b413bef85d9b8bd1f042d5f328695e4a798da3b9c2056473f2784bfe8d | d494c4c0ed50f2617c593903ca5cb43efed9eabcde5817d88ccfb100963f86cc |
| `task3-double-lilypad/prep/rehearsal/p9m_path2a/MERGED.txt` | scrub R1 | 8e9011864f8d94bb455bca7351a6267b13a8b35a7c3aeef4761977890b421c24 | 3e25ad1d41b125798890c6bf2dd1e93029d00f88242380581da5fddfba481801 |
| `task3-double-lilypad/prep/rehearsal/p9m_path2a/plan.json` | scrub R1 | e10b36100c0279aa96dc0b6cfc3a4616ef93be6006fc5b7ec8d51c9419c140ef | 8f79e42a35e39d557243099d418dd03909cfd25d8e54c3bc1e99b9b9d294a0b8 |
| `task3-double-lilypad/run_16.py` | wording: lab-only sentence in a comment; wording: made accurate | 6955188026653dc2623db53e7862ea8604b0f752850b3cf3635ecb278d4eb8f7 | 914bb97b7c8b64d2cd1345a29b576f1bdd6454d690162e5bc17dda56b98fc21b |

## 7. Added on 2026-12-25 (second release)

* New folder `lean-s1-s2/`: Lean 4 proofs of the rules S1 and S2, of the last-helper filter L3, of one direction of L1 and of the step from the 6-register puzzle, with a page that puts every statement beside the text and one check script.
* `README.md`, the title line of `task3-double-lilypad/LEMMAS-V3.md` and this page were updated to say so, and `MANIFEST.sha256` was written anew.
* Nothing else was touched: no program, no output file and no number in a result file. The other lab texts still say that nothing is machine-checked; see "Known slips in the lab texts" in `README.md`.

## 8. Changed on 2026-12-26 (third release)

* The search was written again in Lean 4, proved to skip nothing and run inside Lean. It has its own repository: https://github.com/AiProphet13/at_least_17.
* `README.md`, `lean-s1-s2/README.md` and `lean-s1-s2/STATEMENTS-VS-TEXT.md` say so now, this page has this section, and `MANIFEST.sha256` was written anew.
* Nothing else was touched: no program, no proof, no output file and no number in a result file.
