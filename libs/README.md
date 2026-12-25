# Libraries our pages use

Copies of open source files, so that our tools ask no other site for anything. Unchanged from their packages.

| Folder | What | From | Licence |
|---|---|---|---|
| pdfjs-4.10.38 | Mozilla's PDF reader | npm `pdfjs-dist` 4.10.38, `legacy/build` | Apache-2.0 |
| pyodide-0.27.2 | Python in the browser | Pyodide 0.27.2 release | MPL-2.0, https://github.com/pyodide/pyodide (it includes CPython, PSF licence, https://docs.python.org/3/license.html) |
| tesseract-5.1.1, tesseract-7.0.0 | Reads text in pictures | npm `tesseract.js` and `tesseract.js-core` | Apache-2.0 |
| tessdata | Language files | npm `@tesseract.js-data/*` 1.0.0, `4.0.0_best_int` | Apache-2.0, https://github.com/tesseract-ocr/tessdata_best |

`sha256sum -c SHA256SUMS` checks the files.
