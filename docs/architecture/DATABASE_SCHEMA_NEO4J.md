# Neo4j Graph Database Schema
## SENTINEL - AI-Powered Digital Fraud & Threat Intelligence Platform

**Version:** 1.0  
**Date:** 2026-12-13  
**Status:** Draft - Milestone 0  
**Target:** Neo4j 5.x

---

## 1. Graph Data Model Overview

The graph database stores entities extracted from all intelligence modules and their relationships. This enables investigation path exploration, cluster detection, and cross-case correlation.

### 1.1 Node Labels

| Label | Description | Primary Key Property |
|-------|-------------|---------------------|
| `Email` | Email message | `message_id` |
| `URL` | Uniform Resource Locator | `normalized_url` |
| `Domain` | Internet domain name | `fqdn` |
| `IPAddress` | IPv4 or IPv6 address | `address` |
| `FileHash` | Cryptographic file hash | `hash_value` |
| `Account` | Financial/user account | `account_id` |
| `Transaction` | Financial transaction | `txn_id` |
| `Indicator` | Threat intelligence indicator | `stix_id` |
| `Case` | Investigation case | `case_number` |
| `Malware` | Malware family/sample | `name` |
| `ThreatActor` | Threat actor/group | `name` |
| `Campaign` | Threat campaign | `name` |
| `Organization` | Organization entity | `name` |
| `Person` | Person entity | `name` |
| `Location` | Geographic location | `name` |

### 1.2 Relationship Types

| Type | Direction | Description | Properties |
|------|-----------|-------------|------------|
| `CONTAINS` | Email → URL/Indicator | Email contains URL or indicator | `position`, `context` |
| `RESOLVES_TO` | URL/Domain → Domain/IP | DNS resolution | `resolution_type`, `timestamp`, `ttl` |
| `CONNECTED_TO` | IP → IP, Domain → Domain | Network connection | `connection_type`, `strength`, `first_seen`, `last_seen` |
| `OBSERVED_IN` | Any → Case | Entity observed in investigation | `observation_time`, `source_module`, `confidence` |
| `TRANSFERS_TO` | Account → Account | Financial transfer | `amount`, `currency`, `timestamp`, `txn_type` |
| `ASSOCIATED_WITH` | Any → Any | Generic association | `association_type`, `confidence`, `evidence_refs` |
| `INDICATES` | Indicator → Malware/Actor/Campaign | Indicator points to threat | `confidence`, `source` |
| `ATTRIBUTED_TO` | Malware → ThreatActor | Malware attributed to actor | `confidence`, `source` |
| `PART_OF` | Actor → Campaign, Malware → Campaign | Membership | `role`, `first_seen`, `last_seen` |
| `HAS_INDICATOR` | Actor/Campaign → Indicator | Entity has indicator | `confidence` |
| `MENTIONS` | Email → Organization/Person/Location | Email mentions entity | `context`, `confidence` |

---

## 2. Node Property Definitions

### 2.1 Email Node
```cypher
CREATE CONSTRAINT email_message_id IF NOT EXISTS
FOR (e:Email) REQUIRE e.message_id IS UNIQUE;

CREATE INDEX email_from_addr IF NOT EXISTS FOR (e:Email) ON (e.from_addr);
CREATE INDEX email_date IF NOT EXISTS FOR (e:Email) ON (e.date);
CREATE INDEX email_subject_trigram IF NOT EXISTS FOR (e:Email) ON (e.subject);

Properties:
- message_id: String (Message-ID header, primary key)
- subject: String
- from_addr: String (normalized lowercase)
- to_addrs: List<String> (normalized)
- cc_addrs: List<String>
- bcc_addrs: List<String>
- reply_to: String
- date: DateTime (parsed from Date header)
- received_headers: List<String> (for hop analysis)
- body_text: String (truncated to 50k chars)
- body_html: String (truncated)
- has_attachments: Boolean
- attachment_hashes: List<String> (SHA-256)
- headers_json: Map (full headers for forensics)
- source_case: String (case_number that submitted this)
- risk_score: Float (0-100)
- risk_level: String (critical/high/medium/low/informational)
- first_seen: DateTime
- last_seen: DateTime
- analysis_version: String
```

### 2.2 URL Node
```cypher
CREATE CONSTRAINT url_normalized IF NOT EXISTS
FOR (u:URL) REQUIRE u.normalized_url IS UNIQUE;

CREATE INDEX url_domain IF NOT EXISTS FOR (u:URL) ON (u.domain);
CREATE INDEX url_risk_score IF NOT EXISTS FOR (u:URL) ON (u.risk_score);

Properties:
- normalized_url: String (canonical form, primary key)
- original_url: String (as submitted)
- scheme: String (http/https)
- domain: String (registrable domain, lowercase)
- subdomain: String
- path: String
- query_params: Map<String, List<String>>
- fragment: String
- url_length: Integer
- entropy: Float
- suspicious_tokens: List<String>
- ip_based: Boolean
- port: Integer
- path_depth: Integer
- has_credentials: Boolean
- redirect_chain: List<String> (if analyzed)
- final_url: String (after redirects)
- ssl_info: Map (cert info if fetched)
- domain_age_days: Integer (if available)
- registrar: String
- risk_score: Float (0-100)
- risk_level: String
- prediction_label: String (phishing/malware/benign/suspicious)
- prediction_confidence: Float
- model_version: String
- threat_intel_sources: List<String>
- first_seen: DateTime
- last_seen: DateTime
- analysis_version: String
```

### 2.3 Domain Node
```cypher
CREATE CONSTRAINT domain_fqdn IF NOT EXISTS
FOR (d:Domain) REQUIRE d.fqdn IS UNIQUE;

CREATE INDEX domain_registrable IF NOT EXISTS FOR (d:Domain) ON (d.registrable_domain);
CREATE INDEX domain_tld IF NOT EXISTS FOR (d:Domain) ON (d.tld);
CREATE INDEX domain_risk_score IF NOT EXISTS FOR (d:Domain) ON (d.risk_score);

Properties:
- fqdn: String (fully qualified domain name, lowercase, primary key)
- registrable_domain: String (e.g., example.com)
- subdomain: String (e.g., www, mail, suspicious-string)
- tld: String (com, net, xyz, etc.)
- public_suffix: String (from Public Suffix List)
- is_subdomain: Boolean
- subdomain_depth: Integer
- creation_date: Date (WHOIS)
- expiry_date: Date
- registrar: String
- registrant_org: String
- registrant_email: String
- nameservers: List<String>
- mx_records: List<String>
- txt_records: List<String>
- ip_addresses: List<String> (resolved)
- asn: Integer
- asn_org: String
- country: String
- is_parked: Boolean
- is_dga: Boolean (algorithmic detection)
- risk_score: Float
- risk_level: String
- threat_intel_matches: List<Map> (source, confidence, tags)
- first_seen: DateTime
- last_seen: DateTime
```

### 2.4 IPAddress Node
```cypher
CREATE CONSTRAINT ip_address IF NOT EXISTS
FOR (ip:IPAddress) REQUIRE ip.address IS UNIQUE;

CREATE INDEX ip_asn IF NOT EXISTS FOR (ip:IPAddress) ON (ip.asn);
CREATE INDEX ip_country IF NOT EXISTS FOR (ip:IPAddress) ON (ip.country);
CREATE INDEX ip_is_private IF NOT EXISTS FOR (ip:IPAddress) ON (ip.is_private);

Properties:
- address: String (IPv4 or IPv6, primary key)
- version: Integer (4 or 6)
- is_private: Boolean (RFC 1918, loopback, link-local, etc.)
- is_reserved: Boolean
- asn: Integer
- asn_org: String
- asn_country: String
- country: String
- region: String
- city: String
- latitude: Float
- longitude: Float
- is_hosting: Boolean (datacenter/VPN/proxy)
- is_tor: Boolean
- is_proxy: Boolean
- abuse_contact: String
- network_range: String (CIDR)
- risk_score: Float
- risk_level: String
- threat_intel_matches: List<Map>
- first_seen: DateTime
- last_seen: DateTime
```

### 2.5 FileHash Node
```cypher
CREATE CONSTRAINT filehash_value IF NOT EXISTS
FOR (f:FileHash) REQUIRE f.hash_value IS UNIQUE;

CREATE INDEX filehash_type IF NOT EXISTS FOR (f:FileHash) ON (f.hash_type);

Properties:
- hash_value: String (primary key)
- hash_type: String (md5, sha1, sha256, sha512, ssdeep, tlsh)
- file_name: String
- file_size: Long
- mime_type: String
- magic_bytes: String
- malware_family: String
- malware_type: String (trojan, ransomware, dropper, etc.)
- first_seen: DateTime
- last_seen: DateTime
- threat_intel_sources: List<String>
- yara_matches: List<String>
- risk_score: Float
- risk_level: String
```

### 2.6 Account Node
```cypher
CREATE CONSTRAINT account_id IF NOT EXISTS
FOR (a:Account) REQUIRE a.account_id IS UNIQUE;

CREATE INDEX account_institution IF NOT EXISTS FOR (a:Account) ON (a.institution);
CREATE INDEX account_type IF NOT EXISTS FOR (a:Account) ON (a.type);

Properties:
- account_id: String (primary key, masked for display)
- type: String (checking, savings, credit, crypto, wallet, etc.)
- institution: String (bank/payment processor name)
- institution_country: String
- currency: String (ISO 4217)
- risk_profile: String (low/medium/high/critical)
- account_holder: String (masked)
- kyc_status: String (verified/unverified/enhanced)
- first_seen: DateTime
- last_activity: DateTime
- transaction_count_30d: Integer
- total_volume_30d: Float
- avg_transaction_amount: Float
- counterparty_count: Integer
- risk_score: Float
- risk_level: String
```

### 2.7 Transaction Node
```cypher
CREATE CONSTRAINT txn_id IF NOT EXISTS
FOR (t:Transaction) REQUIRE t.txn_id IS UNIQUE;

CREATE INDEX txn_timestamp IF NOT EXISTS FOR (t:Transaction) ON (t.timestamp);
CREATE INDEX txn_amount IF NOT EXISTS FOR (t:Transaction) ON (t.amount);

Properties:
- txn_id: String (primary key)
- amount: Float
- currency: String
- timestamp: DateTime
- txn_type: String (debit, credit, transfer, payment, withdrawal, deposit)
- status: String (completed, pending, failed, reversed)
- merchant_name: String
- merchant_category: String (MCC code)
- merchant_country: String
- counterparty_account: String (masked)
- counterparty_name: String
- counterparty_country: String
- channel: String (online, pos, atm, wire, ach, crypto)
- device_fingerprint: String
- ip_address: String
- geo_distance_km: Float (from account's usual location)
- velocity_1h: Integer (txns in last hour)
- velocity_24h: Integer
- amount_zscore: Float (vs account history)
- is_anomalous: Boolean
- anomaly_score: Float
- anomaly_reasons: List<String>
- model_version: String
- risk_score: Float
- risk_level: String
- case_numbers: List<String> (linked investigations)
- first_seen: DateTime
```

### 2.8 Indicator Node (STIX 2.1)
```cypher
CREATE CONSTRAINT indicator_stix_id IF NOT EXISTS
FOR (i:Indicator) REQUIRE i.stix_id IS UNIQUE;

CREATE INDEX indicator_type IF NOT EXISTS FOR (i:Indicator) ON (i.indicator_type);
CREATE INDEX indicator_value IF NOT EXISTS FOR (i:Indicator) ON (i.value);
CREATE INDEX indicator_source IF NOT EXISTS FOR (i:Indicator) ON (i.source);
CREATE INDEX indicator_valid_from IF NOT EXISTS FOR (i:Indicator) ON (i.valid_from);

Properties:
- stix_id: String (STIX ID, primary key)
- indicator_type: String (url, domain, ip, file_hash, email, cidr, mutex, registry_key, etc.)
- value: String (the indicator value)
- normalized_value: String (canonical form)
- pattern: String (STIX pattern)
- pattern_type: String (stix)
- source: String (phishtank, openphish, urlhaus, stix_feed, manual)
- source_reference: String (URL or ID in source)
- confidence: Float (0-1)
- severity: String (critical/high/medium/low)
- labels: List<String> (malicious-activity, phishing, malware, etc.)
- malware_families: List<String>
- threat_actors: List<String>
- campaigns: List<String>
- kill_chain_phases: List<String>
- valid_from: DateTime
- valid_until: DateTime
- created: DateTime
- modified: DateTime
- description: String
- external_references: List<Map> (source_name, url, external_id)
- is_active: Boolean
- first_seen: DateTime
- last_seen: DateTime
```

### 2.9 Case Node
```cypher
CREATE CONSTRAINT case_number IF NOT EXISTS
FOR (c:Case) REQUIRE c.case_number IS UNIQUE;

CREATE INDEX case_status IF NOT EXISTS FOR (c:Case) ON (c.status);
CREATE INDEX case_risk_level IF NOT EXISTS FOR (c:Case) ON (c.risk_level);
CREATE INDEX case_created IF NOT EXISTS FOR (c:Case) ON (c.created_at);

Properties:
- case_number: String (SNT-2026-000001, primary key)
- title: String
- description: String
- status: String (open/triage/investigating/closed/false_positive)
- risk_level: String
- risk_score: Float
- risk_assessment_json: Map
- creator_id: String (user UUID)
- assignee_id: String
- tags: List<String>
- priority: Integer
- due_date: DateTime
- created_at: DateTime
- updated_at: DateTime
- closed_at: DateTime
- closed_by: String
```

### 2.10 Malware, ThreatActor, Campaign Nodes
```cypher
CREATE CONSTRAINT malware_name IF NOT EXISTS FOR (m:Malware) REQUIRE m.name IS UNIQUE;
CREATE CONSTRAINT actor_name IF NOT EXISTS FOR (a:ThreatActor) REQUIRE a.name IS UNIQUE;
CREATE CONSTRAINT campaign_name IF NOT EXISTS FOR (c:Campaign) REQUIRE c.name IS UNIQUE;

CREATE INDEX malware_type IF NOT EXISTS FOR (m:Malware) ON (m.type);
CREATE INDEX actor_type IF NOT EXISTS FOR (a:ThreatActor) ON (a.type);
CREATE INDEX campaign_status IF NOT EXISTS FOR (c:Campaign) ON (c.status);

Malware Properties:
- name: String
- type: String (trojan, ransomware, botnet, apt, etc.)
- aliases: List<String>
- description: String
- first_seen: DateTime
- last_seen: DateTime
- is_active: Boolean
- references: List<String>

ThreatActor Properties:
- name: String
- type: String (apt, cybercrime, hacktivist, insider, etc.)
- aliases: List<String>
- description: String
- motivation: List<String>
- sophistication: String (low/medium/high)
- origin_country: String
- first_seen: DateTime
- last_seen: DateTime
- is_active: Boolean
- references: List<String>

Campaign Properties:
- name: String
- description: String
- objective: String
- status: String (planning, active, dormant, concluded)
- first_seen: DateTime
- last_seen: DateTime
- targets: List<String> (sectors, regions, organizations)
- references: List<String>
```

---

## 3. Relationship Property Definitions

### 3.1 CONTAINS (Email → URL/Indicator/FileHash)
```cypher
Properties:
- position: Integer (character offset in body)
- context: String (surrounding text, 100 chars)
- extraction_method: String (regex, ml, manual)
- confidence: Float
```

### 3.2 RESOLVES_TO (URL/Domain → Domain/IPAddress)
```cypher
Properties:
- resolution_type: String (A, AAAA, CNAME, MX, NS, TXT)
- timestamp: DateTime (when resolved)
- ttl: Integer (seconds)
- resolver: String (which DNS resolver used)
- is_authoritative: Boolean
```

### 3.3 CONNECTED_TO (IP → IP, Domain → Domain)
```cypher
Properties:
- connection_type: String (co_hosted, same_asn, same_subnet, redirect, referral, iframe, api_call)
- strength: Float (0-1, confidence in connection)
- first_seen: DateTime
- last_seen: DateTime
- observation_count: Integer
- source: String (passive_dns, ssl_cert, html_analysis, threat_feed)
- evidence_refs: List<String> (analysis result IDs)
```

### 3.4 OBSERVED_IN (Any → Case)
```cypher
Properties:
- observation_time: DateTime
- source_module: String (url_engine, message_engine, transaction_engine, graph_engine, manual)
- confidence: Float
- evidence_id: String (link to PostgreSQL evidence record)
- analysis_result_id: String (link to PostgreSQL analysis result)
- tags: List<String> (added by analyst)
```

### 3.5 TRANSFERS_TO (Account → Account)
```cypher
Properties:
- amount: Float
- currency: String
- timestamp: DateTime
- txn_type: String (transfer, payment, withdrawal, deposit, crypto)
- txn_id: String (reference to Transaction node)
- status: String
- channel: String
- is_suspicious: Boolean
- anomaly_score: Float
```

### 3.6 ASSOCIATED_WITH (Any → Any)
```cypher
Properties:
- association_type: String (shared_indicator, same_infrastructure, same_campaign, temporal_correlation, behavioral_similarity)
- confidence: Float (0-1)
- evidence_refs: List<String>
- detection_method: String (graph_algorithm, ml_model, analyst, threat_feed)
- first_detected: DateTime
- last_confirmed: DateTime
```

### 3.7 INDICATES (Indicator → Malware/ThreatActor/Campaign)
```cypher
Properties:
- confidence: Float
- source: String
- valid_from: DateTime
- valid_until: DateTime
```

### 3.8 ATTRIBUTED_TO (Malware → ThreatActor)
```cypher
Properties:
- confidence: Float
- source: String
- attribution_type: String (exclusive, shared, suspected)
- valid_from: DateTime
- valid_until: DateTime
```

### 3.9 PART_OF (ThreatActor → Campaign, Malware → Campaign)
```cypher
Properties:
- role: String (operator, developer, affiliate, infrastructure_provider)
- first_seen: DateTime
- last_seen: DateTime
- confidence: Float
```

### 3.10 HAS_INDICATOR (ThreatActor/Campaign → Indicator)
```cypher
Properties:
- confidence: Float
- context: String
```

### 3.11 MENTIONS (Email → Organization/Person/Location)
```cypher
Properties:
- context: String (sentence containing mention)
- confidence: Float
- extraction_method: String (ner_spacy, ner_transformer, regex)
- start_offset: Integer
- end_offset: Integer
```

---

## 4. Indexes and Constraints Summary

```cypher
// Unique Constraints (Primary Keys)
CREATE CONSTRAINT email_message_id IF NOT EXISTS FOR (e:Email) REQUIRE e.message_id IS UNIQUE;
CREATE CONSTRAINT url_normalized IF NOT EXISTS FOR (u:URL) REQUIRE u.normalized_url IS UNIQUE;
CREATE CONSTRAINT domain_fqdn IF NOT EXISTS FOR (d:Domain) REQUIRE d.fqdn IS UNIQUE;
CREATE CONSTRAINT ip_address IF NOT EXISTS FOR (ip:IPAddress) REQUIRE ip.address IS UNIQUE;
CREATE CONSTRAINT filehash_value IF NOT EXISTS FOR (f:FileHash) REQUIRE f.hash_value IS UNIQUE;
CREATE CONSTRAINT account_id IF NOT EXISTS FOR (a:Account) REQUIRE a.account_id IS UNIQUE;
CREATE CONSTRAINT txn_id IF NOT EXISTS FOR (t:Transaction) REQUIRE t.txn_id IS UNIQUE;
CREATE CONSTRAINT indicator_stix_id IF NOT EXISTS FOR (i:Indicator) REQUIRE i.stix_id IS UNIQUE;
CREATE CONSTRAINT case_number IF NOT EXISTS FOR (c:Case) REQUIRE c.case_number IS UNIQUE;
CREATE CONSTRAINT malware_name IF NOT EXISTS FOR (m:Malware) REQUIRE m.name IS UNIQUE;
CREATE CONSTRAINT actor_name IF NOT EXISTS FOR (a:ThreatActor) REQUIRE a.name IS UNIQUE;
CREATE CONSTRAINT campaign_name IF NOT EXISTS FOR (c:Campaign) REQUIRE c.name IS UNIQUE;

// Performance Indexes
CREATE INDEX email_from_addr IF NOT EXISTS FOR (e:Email) ON (e.from_addr);
CREATE INDEX email_date IF NOT EXISTS FOR (e:Email) ON (e.date);
CREATE INDEX email_subject_trigram IF NOT EXISTS FOR (e:Email) ON (e.subject);

CREATE INDEX url_domain IF NOT EXISTS FOR (u:URL) ON (u.domain);
CREATE INDEX url_risk_score IF NOT EXISTS FOR (u:URL) ON (u.risk_score);

CREATE INDEX domain_registrable IF NOT EXISTS FOR (d:Domain) ON (d.registrable_domain);
CREATE INDEX domain_tld IF NOT EXISTS FOR (d:Domain) ON (d.tld);
CREATE INDEX domain_risk_score IF NOT EXISTS FOR (d:Domain) ON (d.risk_score);

CREATE INDEX ip_asn IF NOT EXISTS FOR (ip:IPAddress) ON (ip.asn);
CREATE INDEX ip_country IF NOT EXISTS FOR (ip:IPAddress) ON (ip.country);
CREATE INDEX ip_is_private IF NOT EXISTS FOR (ip:IPAddress) ON (ip.is_private);

CREATE INDEX filehash_type IF NOT EXISTS FOR (f:FileHash) ON (f.hash_type);

CREATE INDEX account_institution IF NOT EXISTS FOR (a:Account) ON (a.institution);
CREATE INDEX account_type IF NOT EXISTS FOR (a:Account) ON (a.type);

CREATE INDEX txn_timestamp IF NOT EXISTS FOR (t:Transaction) ON (t.timestamp);
CREATE INDEX txn_amount IF NOT EXISTS FOR (t:Transaction) ON (t.amount);

CREATE INDEX indicator_type IF NOT EXISTS FOR (i:Indicator) ON (i.indicator_type);
CREATE INDEX indicator_value IF NOT EXISTS FOR (i:Indicator) ON (i.value);
CREATE INDEX indicator_source IF NOT EXISTS FOR (i:Indicator) ON (i.source);
CREATE INDEX indicator_valid_from IF NOT EXISTS FOR (i:Indicator) ON (i.valid_from);

CREATE INDEX case_status IF NOT EXISTS FOR (c:Case) ON (c.status);
CREATE INDEX case_risk_level IF NOT EXISTS FOR (c:Case) ON (c.risk_level);
CREATE INDEX case_created IF NOT EXISTS FOR (c:Case) ON (c.created_at);

CREATE INDEX malware_type IF NOT EXISTS FOR (m:Malware) ON (m.type);
CREATE INDEX actor_type IF NOT EXISTS FOR (a:ThreatActor) ON (a.type);
CREATE INDEX campaign_status IF NOT EXISTS FOR (c:Campaign) ON (c.status);

// Full-text Search Indexes
CALL db.index.fulltext.createNodeIndex(
    'entitySearch',
    ['Email', 'URL', 'Domain', 'IPAddress', 'FileHash', 'Account', 'Transaction', 'Indicator', 'Case', 'Malware', 'ThreatActor', 'Campaign'],
    ['message_id', 'subject', 'from_addr', 'normalized_url', 'domain', 'fqdn', 'address', 'hash_value', 'account_id', 'txn_id', 'value', 'case_number', 'name', 'title', 'description'],
    {analyzer: 'standard'}
);
```

---

## 5. Common Query Patterns

### 5.1 Entity Neighborhood Expansion (Graph Explorer)
```cypher
// Get 2-hop neighborhood for a node
MATCH (n {fqdn: $domain}) // or normalized_url, address, etc.
CALL apoc.path.subgraphAll(n, {
    maxLevel: 2,
    relationshipFilter: 'RESOLVES_TO|CONNECTED_TO|CONTAINS|OBSERVED_IN|ASSOCIATED_WITH|TRANSFERS_TO|INDICATES|ATTRIBUTED_TO|PART_OF|HAS_INDICATOR|MENTIONS',
    labelFilter: '+Email|+URL|+Domain|+IPAddress|+FileHash|+Account|+Transaction|+Indicator|+Case|+Malware|+ThreatActor|+Campaign|+Organization|+Person|+Location'
})
YIELD nodes, relationships
RETURN nodes, relationships;
```

### 5.2 Investigation Case Subgraph
```cypher
// Get all entities linked to a case
MATCH (c:Case {case_number: $case_number})<-[:OBSERVED_IN]-(entity)
OPTIONAL MATCH (entity)-[r]-(related)
WHERE NOT related:Case
RETURN c, collect(DISTINCT entity) AS entities, collect(DISTINCT r) AS relationships;
```

### 5.3 Shared Indicator Discovery (Cross-Case Correlation)
```cypher
// Find cases sharing indicators
MATCH (c1:Case)<-[:OBSERVED_IN]-(e1)-[:ASSOCIATED_WITH {association_type: 'shared_indicator'}]-(e2)-[:OBSERVED_IN]->(c2:Case)
WHERE c1 <> c2
WITH c1, c2, collect(DISTINCT e1) AS shared_entities, count(*) AS shared_count
WHERE shared_count >= 2
RETURN c1.case_number, c2.case_number, shared_count, shared_entities
ORDER BY shared_count DESC;
```

### 5.4 Suspicious Cluster Detection
```cypher
// Louvain community detection on indicator graph
CALL gds.louvain.write('indicator-graph', {
    writeProperty: 'community_id',
    relationshipTypes: ['ASSOCIATED_WITH', 'CONNECTED_TO', 'RESOLVES_TO'],
    nodeLabels: ['URL', 'Domain', 'IPAddress', 'Indicator', 'Email', 'FileHash']
})
YIELD communityCount, modularity, modularities;

// Find high-risk communities
MATCH (n)
WHERE n.community_id IS NOT NULL
WITH n.community_id AS community, 
     collect(n) AS nodes,
     avg(n.risk_score) AS avg_risk,
     count(*) AS size
WHERE size >= 3 AND avg_risk > 60
RETURN community, size, avg_risk, nodes
ORDER BY avg_risk DESC;
```

### 5.5 Investigation Path Exploration
```cypher
// Shortest path between two entities (bounded)
MATCH (source {normalized_url: $url1}), (target {address: $ip1})
MATCH path = shortestPath((source)-[:RESOLVES_TO|CONNECTED_TO|CONTAINS|ASSOCIATED_WITH|TRANSFERS_TO*1..6]-(target))
RETURN path
LIMIT 10;

// All paths between entities (for investigation trails)
MATCH (source {fqdn: $domain1}), (target {fqdn: $domain2})
MATCH path = (source)-[:RESOLVES_TO|CONNECTED_TO|ASSOCIATED_WITH*1..4]-(target)
RETURN path
LIMIT 20;
```

### 5.6 Centrality Analysis for Prioritization
```cypher
// PageRank on indicator graph
CALL gds.pageRank.write('indicator-graph', {
    writeProperty: 'pagerank_score',
    relationshipTypes: ['ASSOCIATED_WITH', 'CONNECTED_TO', 'RESOLVES_TO'],
    nodeLabels: ['URL', 'Domain', 'IPAddress', 'Indicator', 'Email', 'FileHash'],
    dampingFactor: 0.85,
    maxIterations: 20
});

// Betweenness centrality for bridge detection
CALL gds.betweenness.write('indicator-graph', {
    writeProperty: 'betweenness_score',
    relationshipTypes: ['ASSOCIATED_WITH', 'CONNECTED_TO'],
    nodeLabels: ['URL', 'Domain', 'IPAddress', 'Indicator']
});

// Get high-centrality entities
MATCH (n:Indicator)
WHERE n.pagerank_score > 0.01 OR n.betweenness_score > 0.001
RETURN n.stix_id, n.value, n.indicator_type, n.pagerank_score, n.betweenness_score
ORDER BY n.pagerank_score DESC;
```

### 5.7 Threat Intelligence Enrichment
```cypher
// Find all indicators matching an entity
MATCH (i:Indicator)
WHERE i.normalized_value = $entity_value
  AND i.is_active = true
  AND (i.valid_until IS NULL OR i.valid_until > datetime())
RETURN i.stix_id, i.indicator_type, i.source, i.confidence, i.severity, 
       i.malware_families, i.threat_actors, i.campaigns, i.labels
ORDER BY i.confidence DESC;
```

### 5.8 Temporal Analysis
```cypher
// Entities observed in time window
MATCH (e)-[r:OBSERVED_IN]->(c:Case)
WHERE r.observation_time >= datetime() - duration({days: 30})
RETURN c.case_number, labels(e)[0] AS entity_type, 
       CASE 
         WHEN 'normalized_url' IN keys(e) THEN e.normalized_url
         WHEN 'fqdn' IN keys(e) THEN e.fqdn
         WHEN 'address' IN keys(e) THEN e.address
         WHEN 'hash_value' IN keys(e) THEN e.hash_value
         ELSE e.message_id
       END AS entity_value,
       r.observation_time, r.source_module
ORDER BY r.observation_time DESC;
```

---

## 6. Graph Projection for GDS (Graph Data Science)

```cypher
// Create native projection for algorithms
CALL gds.graph.project(
    'indicator-graph',
    ['URL', 'Domain', 'IPAddress', 'Indicator', 'Email', 'FileHash', 'Account', 'Transaction'],
    {
        RESOLVES_TO: {orientation: 'UNDIRECTED'},
        CONNECTED_TO: {orientation: 'UNDIRECTED', properties: 'strength'},
        CONTAINS: {orientation: 'UNDIRECTED'},
        ASSOCIATED_WITH: {orientation: 'UNDIRECTED', properties: 'confidence'},
        TRANSFERS_TO: {orientation: 'NATURAL', properties: 'amount'},
        OBSERVED_IN: {orientation: 'REVERSE'},
        INDICATES: {orientation: 'UNDIRECTED'},
        ATTRIBUTED_TO: {orientation: 'UNDIRECTED'},
        PART_OF: {orientation: 'UNDIRECTED'},
        HAS_INDICATOR: {orientation: 'UNDIRECTED'},
        MENTIONS: {orientation: 'UNDIRECTED'}
    },
    {
        nodeProperties: ['risk_score', 'risk_level', 'confidence'],
        relationshipProperties: ['confidence', 'strength', 'amount']
    }
);
```

---

## 7. Data Ingestion Patterns

### 7.1 From URL Engine
```cypher
// Upsert URL and related entities
MERGE (u:URL {normalized_url: $normalized_url})
SET u += $url_props
WITH u
MERGE (d:Domain {fqdn: $domain})
SET d += $domain_props
MERGE (u)-[:RESOLVES_TO {resolution_type: 'A', timestamp: datetime()}]->(d)
WITH u, d
FOREACH (ip IN $resolved_ips |
    MERGE (i:IPAddress {address: ip})
    SET i += $ip_props
    MERGE (d)-[:RESOLVES_TO {resolution_type: 'A', timestamp: datetime()}]->(i)
)
WITH u
MERGE (c:Case {case_number: $case_number})
MERGE (u)-[:OBSERVED_IN {
    observation_time: datetime(),
    source_module: 'url_engine',
    confidence: $confidence,
    evidence_id: $evidence_id,
    analysis_result_id: $analysis_id
}]->(c);
```

### 7.2 From Message Engine
```cypher
// Upsert Email and contained entities
MERGE (e:Email {message_id: $message_id})
SET e += $email_props
WITH e
UNWIND $urls AS url_data
    MERGE (u:URL {normalized_url: url_data.normalized_url})
    SET u += url_data.props
    MERGE (e)-[:CONTAINS {position: url_data.position, context: url_data.context, confidence: url_data.confidence}]->(u)
WITH e
UNWIND $indicators AS ind_data
    MERGE (i:Indicator {stix_id: ind_data.stix_id})
    SET i += ind_data.props
    MERGE (e)-[:CONTAINS {confidence: ind_data.confidence}]->(i)
WITH e
UNWIND $entities AS ent_data
    CALL apoc.merge.node([ent_data.label], {name: ent_data.name}, ent_data.props)
    YIELD node
    MERGE (e)-[:MENTIONS {context: ent_data.context, confidence: ent_data.confidence}]->(node)
WITH e
MERGE (c:Case {case_number: $case_number})
MERGE (e)-[:OBSERVED_IN {
    observation_time: datetime(),
    source_module: 'message_engine',
    confidence: $confidence,
    evidence_id: $evidence_id
}]->(c);
```

### 7.3 From Transaction Engine
```cypher
// Upsert Transaction and accounts
MERGE (t:Transaction {txn_id: $txn_id})
SET t += $txn_props
WITH t
MERGE (src:Account {account_id: $source_account})
SET src += $src_props
MERGE (dst:Account {account_id: $dest_account})
SET dst += $dst_props
MERGE (src)-[:TRANSFERS_TO {
    amount: $amount,
    currency: $currency,
    timestamp: $timestamp,
    txn_type: $txn_type,
    txn_id: $txn_id,
    is_suspicious: $is_anomalous,
    anomaly_score: $anomaly_score
}]->(dst)
WITH t
MERGE (c:Case {case_number: $case_number})
MERGE (t)-[:OBSERVED_IN {
    observation_time: datetime(),
    source_module: 'transaction_engine',
    confidence: $confidence,
    evidence_id: $evidence_id
}]->(c);
```

---

## 8. Maintenance and Cleanup

### 8.1 TTL-Based Indicator Expiration
```cypher
// Daily cleanup of expired indicators
MATCH (i:Indicator)
WHERE i.valid_until IS NOT NULL AND i.valid_until < datetime()
SET i.is_active = false;
```

### 8.2 Orphaned Node Cleanup
```cypher
// Remove nodes with no relationships (except Cases)
MATCH (n)
WHERE NOT (n)-[]-() AND NOT n:Case
DELETE n;
```

### 8.3 Risk Score Recalculation
```cypher
// Periodic risk score update based on graph position
MATCH (n)
WHERE n:URL OR n:Domain OR n:IPAddress OR n:Indicator
WITH n, 
     size((n)<-[:OBSERVED_IN]-()) AS case_count,
     size((n)-[:ASSOCIATED_WITH]-()) AS assoc_count,
     coalesce(n.pagerank_score, 0) AS pr
SET n.risk_score = 
    CASE 
        WHEN n.risk_score IS NULL THEN 10
        ELSE n.risk_score
    END + 
    (case_count * 5) + 
    (assoc_count * 2) + 
    (pr * 1000)
SET n.risk_level = 
    CASE 
        WHEN n.risk_score >= 80 THEN 'critical'
        WHEN n.risk_score >= 60 THEN 'high'
        WHEN n.risk_score >= 40 THEN 'medium'
        WHEN n.risk_score >= 20 THEN 'low'
        ELSE 'informational'
    END;
```

---

## 9. Backup and Export

### 9.1 Full Database Backup
```bash
neo4j-admin database dump neo4j --to-path=/backups --compress
```

### 9.2 Case-Specific Export (for portability)
```cypher
// Export case subgraph as JSON
MATCH (c:Case {case_number: $case_number})<-[:OBSERVED_IN]-(e)
OPTIONAL MATCH (e)-[r]-(related)
WHERE NOT related:Case
WITH collect(DISTINCT e) + collect(DISTINCT related) AS nodes, collect(DISTINCT r) AS rels
RETURN apoc.convert.toJson({nodes: nodes, relationships: rels}) AS graph_json;
```

---

*End of Neo4j Schema Document*