# Querying the graph

This page is a cookbook of example SPARQL queries from `queries/examples/*.rq`. They answer domain questions. They are not the pass/fail checks in [Build and validation](build.md). Run them with `make query-examples`. Each query was run against the live build. The last verified build in the Overview gives the graph size.

**Datasets tagged with a specific ontology-resolved tumor type**, with their DOI. The tumor type here is breast carcinoma, `NCIT:C4872`. The query uses the resolved term. It does not guess how the source data spells "breast cancer":

```sparql
PREFIX cckp: <https://w3id.org/mc2-center/cckp-portal/>

SELECT ?dataset ?name ?doi WHERE {
  ?dataset a cckp:Dataset ;
           cckp:tumorTypeTerm <http://purl.obolibrary.org/obo/NCIT_C4872> ;
           cckp:datasetName ?name .
  OPTIONAL { ?dataset cckp:doi ?doi }
}
```

**Every Publication linked to a Dataset**, with the resolved PubMed IRI of the Publication. This is a real link that resolves. It is not a bare numeric PubMed ID:

```sparql
PREFIX cckp: <https://w3id.org/mc2-center/cckp-portal/>

SELECT ?pub ?title ?pubmedIri ?dataset WHERE {
  ?pub a cckp:Publication ;
       cckp:datasetRef ?dataset ;
       cckp:publicationTitle ?title .
  OPTIONAL { ?pub cckp:pubMedIdIri ?pubmedIri }
}
```

**Output count for each SCDM Program.** The query uses the `cckp:consortiumRef` federation edges that `link_scdm.py` mints. The base portal tables alone cannot answer this question. The query returns one row for each Program and class that has at least one row:

```sparql
PREFIX cckp: <https://w3id.org/mc2-center/cckp-portal/>
PREFIX sagecdm: <https://sage-bionetworks.github.io/SageCommonDataModel/>

SELECT ?programName ?type (COUNT(?s) AS ?n) WHERE {
  ?program a sagecdm:Program ;
           sagecdm:name ?programName .
  ?s cckp:consortiumRef ?program ;
     a ?type .
  VALUES ?type { cckp:Dataset cckp:Publication cckp:Tool }
} GROUP BY ?programName ?type ORDER BY ?programName ?type
```

> Performance note: rdflib is slow with several independent `OPTIONAL` blocks on a graph of this size. Use a single join with `VALUES`, as in the query above.
