# Libraries our pages use

Copies of open source files, so that our tools ask no other site for anything. Unchanged from their packages.

| Folder | What | From | Licence |
|---|---|---|---|
| pdfjs-4.10.38 | Mozilla's PDF reader | npm `pdfjs-dist` 4.10.38, `legacy/build` | Apache-2.0 |
| pyodide-0.27.7 | Python in the browser | npm `pyodide` 0.27.7 (0.27.1 and 0.27.2 don't work on iPhones, see its changelog) | MPL-2.0, https://github.com/pyodide/pyodide, with CPython (PSF licence): `LICENSE` holds both |
| tesseract-5.1.1, tesseract-7.0.0 | Reads text in pictures | npm `tesseract.js` and `tesseract.js-core` | Apache-2.0; what is compiled in: `CORE-THIRD-PARTY-NOTICES.txt` |
| tessdata | Language files | npm `@tesseract.js-data/*` 1.0.0, `4.0.0_best_int` | Apache-2.0, https://github.com/tesseract-ocr/tessdata_best |

`sha256sum -c SHA256SUMS` checks the files.
