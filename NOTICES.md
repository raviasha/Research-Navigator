# Source and distribution notes

On 18 December 2026 the team selected the [MIT licence](LICENSE) for its own software, including the adapted pilot. This local handoff has not been published. Supplied requirements, papers, data and third-party software retain their own terms.

| Material | Provenance and handling |
| --- | --- |
| Requirements | The supplied Revision 4 brief in `docs/reference` is unchanged. Keep the local review archive with the team and obtain clearance before public distribution. |
| Pilot engine | `packages/h2/engine.cjs` adapts the supplied JavaScript. [Pilot inventory and hashes](docs/pilot-review.md) and the [import record](packages/h2/README.md) list source files and modifications. The team confirmed permission for the adaptation. Retain the original pilot attribution and the separate dataset notice. |
| LongMemEval | The development subset is accompanied by its [original MIT notice](packages/h2/LICENCE), copyright 2024 Di Wu. Retain that notice and the source revision. The data licence is separate from the team code decision. |
| Datasaurus Dozen | The [authors’ pinned release](https://github.com/jmatejka/same-stats-different-graphs/tree/b4d82f3a2ff8ef5849fecbdfab6dccafccbc1370) supplies the Figure 6 coordinates and measurement method. Retain the [MIT licence](services/api/research_navigator/reproduction_assets/LICENSE), copyright 2017 jmatejka, alongside the data and adapted statistical worker. See [method and checksums](docs/reproduction.md). |
| Papers | The [two-paper manifest](fixtures/corpus/manifest.json) provides identifiers, locations and an import recipe. Raw papers are excluded. Recheck permissions for any excerpts and human notes before sharing. |
| Application dependencies | The [Python lock](uv.lock) and [Node lock](package-lock.json) identify third-party packages. The source archive omits installed packages and compiled bundles. Retain upstream notices when distributing any such components. |
| GeoTIFF checks | The source uses NumPy and tifffile under their separate BSD terms. Preserve the upstream licences with redistributed packages. EuroSAT images, TorchGeo split files, downloaded papers and private research reports stay outside the source release. |
| Models and services | Weights, the Ollama runtime, provider credentials and local caches stay outside the source package. The local model came with an Apache 2.0 licence layer. Check distribution terms independently before bundling binaries or weights. |

## Local packaging

Review `git ls-files` and `git status --short`. Include only team project files, supplied reference and development inputs, locked configuration, test fixtures, prompts, documentation and the summarised verification register. Check for private content in free text, evaluation cases and outputs. Do not include `.local`, `.env`, raw logs, uploads, PDFs, test traces or credentials. The historical check summary in `docs/verification` uses selected fields only.

The prepared team ZIP contains the reviewed working tree, including additions, and selected redacted exports under `submission/`. Check the included file inventory and run `shasum -a 256 -c SHA256SUMS` from the extracted project. The checksum for the entire ZIP is supplied separately.

For a future **source-only** snapshot, first confirm all intended source files, licence and notices have been committed. The following command omits working tree changes and separate exports. It cannot reproduce the prepared evidence package.

```sh
mkdir -p .local/handoff
git archive --format=zip --prefix=Research-Navigator/ -o .local/handoff/Research-Navigator-Phase-1.zip HEAD
shasum -a 256 .local/handoff/Research-Navigator-Phase-1.zip
```

Before preparing a public release, review permissions for the supplied reference brief and any excerpts, separate any restricted evaluation material, complete human and live checks, verify the distribution inventory and obtain team publication approval.

### VADER

Hutto & Gilbert, ICWSM 2014. [VADER source and materials](https://github.com/cjhutto/vaderSentiment/tree/44fc044cd877310ee8278a0eadf34bcd50d41d06). Code copyright © 2016 C.J. Hutto, MIT. Retain upstream LICENSE.txt and follow corpus and publication terms. The optional checkout remains local. No third-party VADER implementation, paper or raw datasets are included in the demo.
