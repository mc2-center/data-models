A **Dataset** refers to a structured collection of data that is organized for analysis, sharing, and research. Datasets can include various types of information such as demographic statistics, experimental results, or survey responses. In  MC<sup>2</sup> Center-supported projects, dataset entries help ensure data is properly categorized, easily retrievable, and compliant with sharing and storage requirements.

This model outlines key attributes that describe and manage datasets, including metadata about the data type, format, number of samples, and related grant information. By maintaining these attributes, datasets can be efficiently tracked and referenced within data repositories.


## Why You Should Contribute Dataset Entries

A dataset entry lists your data on the Cancer Complexity Knowledge Portal (CCKP). You can list data stored in Synapse or in a repository such as GEO, dbGaP, or Zenodo. The entry records assay, species, tumor type, and tissue, so researchers can find and cite the data. Dataset entries are required to share data through the CCKP.


### Who Should Be Contributing Dataset Entries?

1. **Principal Investigators (PIs)** – Increase the visibility and impact of your research by contributing properly cataloged datasets, making it easier for others to cite and use your work.  
2. **Data Managers** – Improve data organization and retrieval, reducing time spent on requests for data clarification and documentation during audits.  
3. **Research Staff** – Simplify project reporting by ensuring that datasets are complete with accurate descriptions, grant associations, and metadata.  
4. **Collaborators and Partners** – Enhance data interoperability across multiple institutions by contributing standardized entries that support shared research initiatives. 


## Download Template

Download the [DatasetView CSV template](https://github.com/mc2-center/data-models/raw/main/templates/DatasetView.csv) to enter your data.

## Example Data Entry

{{ read_csv('dataset/exampleColumn.csv', keep_default_na=False) }}

See [Data Use Codes (DUO)](duo.md) for the codes that this template uses.


## Full Field Reference

{{ read_csv('dataset/reference.csv', keep_default_na=False) }}
