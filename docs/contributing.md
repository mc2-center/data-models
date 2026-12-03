Thank you for contributing to the MC2 Center data models project!

### Development process

To edit the data model, modify the project in your own fork or in a feature
branch, then issue a PR once you are ready for the MC2 Center internal data
team to review and discuss.

Generally, you should:

1. **(If you're a first time contributor)** Create your own copy of the 
    project by either cloning or forking the [data-models repo].

2. **Branch off `main` and develop your contribution(s)**. Ensure `main` is
   up-to-date in your local project before creating a new feature branch.

3. **Before you push model changes, run `make all`** in your local project.
   This command updates `mc2.model.csv`, `mc2.model.jsonld`, the JSON
   Schemas, and the CSV templates. Commit the files that it changes.

4. **Push changes** to the feature branch.  For best practice:
      - commit related changes together
      - commit often
      - avoid committing half-done work
      - write git messages that are brief enough to read but detailed
        enough to understand

5. **Open a PR to (upstream) `main` once ready.** Follow our PR template.
   Someone from the MC2 Center internal data team will then review, and either
   approve + merge or ask for further discussion.

### Releasing a new version

This repository has a workflow in-place that will auto-update the next
release draft. Whenever a PR is merged, the workflow will run and add the
PR to the draft.

For versioning, this project adopts [Semantic Versioning] (SemVer), which the
workflow will also determine, based on the PR(s) included in the next planned
release. Specifically:

- any PR labeled with `major` will increment `x`
- any PR labeled with `minor` will increment `y`
- any PR labeled with `patch` will increment `z`

Use the `non-release` label for a PR that is not about the data models.

!!!note
    Only _one_ number will increment, where `x` will take precedence, followed
    by `y`, then finally `z`.

Publishing a release can only be done by the MC2 Center internal data team. To
release a new version, go to [Releases] > edit the release draft > **Publish release**.

### Updating documentation

The Data Models Explorer uses [MkDocs], [mkdocs-table-reader-plugin], and the
[Material theme] (as well as [pandas] for the `hooks.py` script).

- **Update the docs site:**

    The docs site is configured to rebuild automatically whenever a change
    is found in the `docs` folder, `mc2.model.csv`, or `mkdocs.yml`
    (the MkDocs configuration file). No further manual steps are required.

- **To add a new page:**

    Create a Markdown file in `docs`, then add the page to the list in
    `nav.yml`.

- **To use the placeholders on a model page:**

    Pages in `docs/model` use two placeholders. Write `<!-- template-link -->`
    to add the sentence that links to the CSV template of the model. Write
    `<!-- full-reference -->` to add the "Full Field Reference" heading and
    table. The build finds the model from the file name of the page. The
    build fails if the template file is not in `templates`.

- **To test your changes:**

    Build a local docs site that will auto-reload with any changes:

    ```console
    mkdocs serve
    ```

    This will serve the documentation on http://127.0.0.1:8000. Enter Ctrl + C
    to close the server.

    Before you can test locally, you will first need to install the dependencies
    (ideally in a virtual environment), e.g.

    ```console
    python -m venv .venv
    source .venv/bin/activate
    pip install -r requirements.txt
    ```

### I want to contribute something else...

If there is something you'd like to contribute that was not covered on this page,
please reach out to us on the [Discussions board]!

[data-models repo]: https://github.com/mc2-center/data-models
[Semantic Versioning]: https://semver.org/
[Releases]: https://github.com/mc2-center/data-models/releases
[MKDocs]: https://www.mkdocs.org/
[mkdocs-table-reader-plugin]: https://timvink.github.io/mkdocs-table-reader-plugin/
[Material theme]: https://squidfunk.github.io/mkdocs-material/
[pandas]: https://pandas.pydata.org/docs/index.html
[Discussions board]: https://github.com/mc2-center/data-models/discussions
