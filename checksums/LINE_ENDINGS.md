# Line endings in the v1.0.0 checksums

The pre-publication manifest of v1.0.0 (`working-copy-manifest-v1.0.0.sha256`) hashed a
Windows working copy. Git normalizes the text files listed in
`.gitattributes` to LF when they are committed, so the bytes at tag `v1.0.0` differ from
that manifest for the 23 files below. For each of them, the tagged blob equals the
working-copy file with CRLF replaced by LF; no other byte differs. The other 112 files,
including every frozen specification in `configs/` and every file marked `-text`, are
identical in both.

`published-bytes-v1.0.0.sha256` lists the exact bytes stored at `v1.0.0` (from
`git cat-file blob`), and `published-bytes-v1.0.1.sha256` those at `v1.0.1`. That file
cannot list its own hash, so it omits itself.

These are the bytes Git stores and serves in source archives and raw downloads. On
Windows, Git checks out files with the `text` attribute using the platform line ending
(CRLF) unless told otherwise, so verify against a GitHub source archive of the tag, or a
clone made with `git -c core.autocrlf=false -c core.eol=lf clone`, for example:
`sha256sum -c checksums/published-bytes-v1.0.1.sha256`. (The v1.0.1 tag's copy of this
note suggested `core.autocrlf=false` alone, which is not enough on Windows.)

| file | working-copy SHA-256 (CRLF) | published SHA-256 (LF, tag v1.0.0) |
|---|---|---|
| `CITATION.cff` | `2671c4d5ea52484a58d4271fe80b72e13f4f6d9f844d5f14d85f4c117c7de510` | `c7b6cbddeb9aa5c0c08ee8b94ce0f075d21cf5d8eec2bbca3c75b0b51f577404` |
| `README.md` | `d8a257270cffbc2fade35675b037e9427dfc233316e040a9b6fe528c2aef4560` | `d940ad16a47c4a405678407f246c062d83383b2aa8c43ccd703e33971a86df24` |
| `docs/PHASE_03A_REPORT.md` | `f227176d7385ef1dbcd03c3070515286a9d680cc611bedbfb2d82f364aa47f5e` | `47d78c4b0a4b9eb80e09a89718c3109f43acda960af3e401c2003f36768815fa` |
| `docs/PHASE_03B_REPORT.md` | `f4618aa38fa0a4e300527413435210dd2d1b4c98823e33147c9b7bab2dfa3d14` | `ab4b2709339f587fc30eead7d65d5480926296c009084186603030153f63f9b3` |
| `docs/PHASE_04_REPORT.md` | `384d3a27c5601ac57d69d3527ac2bffb1de2fd08dd6e37882b2f9722d1128039` | `1eb12ee4db3417d82b0f1e855f650b676f2ad9c5e4ff39dda68bd9715b2b46c1` |
| `docs/PHASE_05A_REPORT.md` | `55e4f50f4a0b84046973ec1fcf692e3b7f849e35667c083fe2cf8b6db6794e9b` | `e9337f258ff415fc17469f4293035caf65f9c272ce3ef21e6216603a57038681` |
| `docs/evidence-ledger.json` | `bf8fa6ca8b64c71e4f71eeee0e20e545c08045d36a4e3915e3fa2d3cb733e70b` | `b649c1db88ad8b9ddf84021693559db902c2116bfe4cacf4edef7983910657d8` |
| `pyproject.toml` | `d5dd4d8e7d105f18b265bb106c339dd62656ba4c1a3dcfa7dfea56f3d93073ea` | `3ad6f4ea0221348aedcae62d057e73bdc30229273f4d685efc219cb4ee47d123` |
| `report/figures/fig_calibration.tex` | `6291345ce787ed6341f79a0056aa0671e19f4cc31bf66f84eef5bf275104dcfc` | `b2714e93edb131f3b13ed2b43e3dfbc9105d3b3c761ea85b7563f4735eeb3f07` |
| `report/figures/fig_fidelity.tex` | `0b1cce742b7c42bd99fbfbfaeb850af7dc112fdcd5233c23c0c46a49259c4089` | `21fbddf08378d34b4975030d31cd8bbe8dd2b1db8ee155002754739f7d415aa4` |
| `report/main.tex` | `b2e70e9974de178e96926852050b03a162e6c246a537fbb3888c8b77174c0c8c` | `f0b791863d38405cfcabaf001c4550bfbca76af370111b0c96441f8367fc48c3` |
| `report/references.bib` | `4b3063bffefbc42597f95454370312719a9b4474ced93172dc85412db44b2097` | `ee12287f288d2fdf1b08901f70d7dcd2c01cc2f1c97a7012ef1a39a5895e65f9` |
| `src/numerical_asr_fidelity/phase04.py` | `9bd1a596753ceec8710ee6ad9f088300c82f0165b1200b43c0b9f2b7118f1f89` | `49458317777e9a56a22a2311ebb1b038c11f7d9179cf7688f96343617070bf2f` |
| `src/numerical_asr_fidelity/phase05a.py` | `5a320563260d61dad8a2f3edb9b86b8bfa1ab32fd3ec8b5b756e97a4e904bc3b` | `c0f79aa452e78b1ef06b633cc1f710a51807667c618ccae9e36b07ece2f3b330` |
| `src/numerical_asr_fidelity/speechsource.py` | `48d9d4a1d567c0448b290f3d0651f9cf09fd85fd79d790f812a4a12110e3af6b` | `9a76305dadcf9d3f6a6a9b717b54f3550dec0df7d94b3887049bc576ad477e86` |
| `tests/test_phase05a.py` | `f3e9a30300523bd7dae571224698e572eb13dd88462d1688786119fa17b4d5ca` | `64ea0e8e914b5f2b4ed0227ca1c45cd1e6f1a4e4abb85688dc0791eb8b1ef4e5` |
| `tests/test_protocol_v2.py` | `de85a5ebc465528fbffe31632ec6808f7f8d2bea39ee1442e99220555ed21678` | `70e5086a90e322eada8967e705e6794d0cdb912ed182d9093903f55b7b557044` |
| `tools/design_power.py` | `dba5aefd1536b01f37cb6328f06e673920cfc30a2a0dcba342801da9be0253e0` | `f78cc5f04b60eea30cafa542580e16ca1d9cf162be25405ebe95b5c54ba17996` |
| `tools/phase04_kaggle.py` | `f2608ae32c24be9c02cb68cf82af80f4b75d47f3e6db360d5ff9a32dd77823f0` | `3d39fb2ce209131817274e4049ff6ed7d457272325d51585ed45920f8bf689a8` |
| `tools/phase04_spec.py` | `d01d456ba57dbbdf5cccf24fee7e55a7a677ea62d097ea92692a70e07aa289a2` | `674d323169e220712955f16262092d99bc7ac9e5aaba429ee89d699359d543f3` |
| `tools/phase04_synth.py` | `83af561c7b44c019aa22266ed3a56d2de2c527c412010edcac29864ca5d16208` | `60e43e155454f71fc80403833d2127df72fe1044df9c2e7588fd66b02eddd70b` |
| `tools/phase05a_decode.py` | `870f9694a8631bdde61e329919423d0c90bde23ddc24b0b29611d5c7d14d7a60` | `8e11123414f1e9a91c3c740245bab01434f32bb167b7f07ad70684fb8056e245` |
| `tools/phase05a_kaggle.py` | `32f479ac33d84df94c8caba06e321485c32de70acf332607c8155e742b5e7ca8` | `d6abbffaec0782285b51bd6adef58ee2d47a618d524a1149804b610fe5bd2d54` |
