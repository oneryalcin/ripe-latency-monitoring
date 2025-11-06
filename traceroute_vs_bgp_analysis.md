# RIPE Atlas Traceroute vs BGP Looking Glass Analysis

**Analysis Date:** 2025-11-05

**Data Source:** `/private/tmp/ripe-atlas-monitoring/data/2025-11-05/2025-11-05_measurements.parquet`


## BGP Looking Glass Predictions

### AS6821 (Makedonski Telekom, North Macedonia)
- **BGP Transit Providers:** AS1299 (Arelion/Telia), AS3356 (Level3), AS174 (Cogent)
- **Expected Path:** AS6821 → AS1299/AS3356/AS174 → US Destination

### AS21246 (IPKO, Kosovo)
- **BGP Transit Providers:** AS5603 → AS5405/AS3356
- **Expected Path:** AS21246 → AS5603 → AS5405/AS3356 → US Destination


## Actual Traceroute Results


### Makedonski Telekom (AS6821) - Probe 62906


#### US-East-1

**Total Measurements:** 95


**AS Path Distribution:**

- `6821 41313  9002 16509` - 95/95 (100.0%)

**Sample Path Details:**
- Source: `79.125.170.130`
- Destination: `54.239.28.168`
- Country Path: `['MK' 'BG' 'GB' 'US']`
- Total Hops: 14.0

**Hop-by-Hop Breakdown:**

```
Hop  IP Address         ASN          Country  AS Name                                 
────────────────────────────────────────────────────────────────────────────────
1    10.10.10.1         Private      N/A      N/A                                     
2    62.162.200.200     AS6821       MK       MT-AS-OWN bul. Orce Nikolov bb, MK      
3    62.162.201.1       AS6821       MK       MT-AS-OWN bul. Orce Nikolov bb, MK      
4    95.158.152.41      AS41313      BG       NOVATEL-AS 2 Kukush str., floor 1, offi 
5    95.158.129.211     AS41313      BG       NOVATEL-AS 2 Kukush str., floor 1, offi 
6    87.245.240.156     AS9002       GB       RETN-AS, GB                             
7    54.239.28.168      AS16509      US       AMAZON-02, US                           
```


#### US-East-2

**Total Measurements:** 95


**AS Path Distribution:**

- `6821 41313  9002 16509` - 95/95 (100.0%)

**Sample Path Details:**
- Source: `79.125.170.130`
- Destination: `52.95.16.123`
- Country Path: `['MK' 'BG' 'GB' 'US']`
- Total Hops: 18.0

**Hop-by-Hop Breakdown:**

```
Hop  IP Address         ASN          Country  AS Name                                 
────────────────────────────────────────────────────────────────────────────────
1    10.10.10.1         Private      N/A      N/A                                     
2    62.162.200.200     AS6821       MK       MT-AS-OWN bul. Orce Nikolov bb, MK      
3    62.162.201.1       AS6821       MK       MT-AS-OWN bul. Orce Nikolov bb, MK      
4    95.158.152.41      AS41313      BG       NOVATEL-AS 2 Kukush str., floor 1, offi 
5    95.158.128.215     AS41313      BG       NOVATEL-AS 2 Kukush str., floor 1, offi 
6    87.245.240.156     AS9002       GB       RETN-AS, GB                             
7    87.245.233.113     AS9002       GB       RETN-AS, GB                             
8    108.166.248.8      AS16509      US       AMAZON-02, US                           
9    52.95.16.123       AS16509      US       AMAZON-02, US                           
```


### IPKO (AS21246) - Probe 61581


#### US-East-1

**Total Measurements:** 95


**AS Path Distribution:**

- `21246  5603  3320 16509` - 95/95 (100.0%)

**Sample Path Details:**
- Source: `46.99.219.99`
- Destination: `54.239.28.168`
- Country Path: `['AL' 'SI' 'DE' 'US']`
- Total Hops: 15.0

**Hop-by-Hop Breakdown:**

```
Hop  IP Address         ASN          Country  AS Name                                 
────────────────────────────────────────────────────────────────────────────────
1    192.168.178.1      Private      N/A      N/A                                     
2    46.99.219.1        AS21246      AL       IPKO-AS, AL                             
3    10.255.231.168     Private      N/A      N/A                                     
4    10.255.233.182     Private      N/A      N/A                                     
5    10.255.233.188     Private      N/A      N/A                                     
6    193.77.122.37      AS5603       SI       SIOL-NET Telekom Slovenije d.d., SI     
7    80.156.163.65      AS3320       DE       DTAG Internet service provider operatio 
8    62.154.5.254       AS3320       DE       DTAG Internet service provider operatio 
9    54.239.28.168      AS16509      US       AMAZON-02, US                           
```


#### US-East-2

**Total Measurements:** 95


**AS Path Distribution:**

- `21246  5603  3320 16509` - 95/95 (100.0%)

**Sample Path Details:**
- Source: `46.99.219.99`
- Destination: `52.95.16.123`
- Country Path: `['AL' 'SI' 'DE' 'US']`
- Total Hops: 15.0

**Hop-by-Hop Breakdown:**

```
Hop  IP Address         ASN          Country  AS Name                                 
────────────────────────────────────────────────────────────────────────────────
1    192.168.178.1      Private      N/A      N/A                                     
2    46.99.219.1        AS21246      AL       IPKO-AS, AL                             
3    10.255.231.168     Private      N/A      N/A                                     
4    10.255.233.182     Private      N/A      N/A                                     
5    10.255.233.188     Private      N/A      N/A                                     
6    193.77.122.37      AS5603       SI       SIOL-NET Telekom Slovenije d.d., SI     
7    80.156.163.65      AS3320       DE       DTAG Internet service provider operatio 
8    62.154.5.225       AS3320       DE       DTAG Internet service provider operatio 
9    52.95.16.123       AS16509      US       AMAZON-02, US                           
```


## Analysis: BGP Predictions vs Actual Paths


### Makedonski Telekom (AS6821)

**Observed AS Path:** `6821 41313  9002 16509`

**BGP Prediction:** AS6821 → AS1299/AS3356/AS174 → Destination

**Actual Path Analysis:**
- First transit AS: **AS41313**
- AS41313 = Telepoint (Bulgaria)
- **MISMATCH:** BGP suggested AS1299/AS3356/AS174, but traffic actually goes through AS41313
- Second transit AS: **AS9002**
- AS9002 = RETN (Reliable European Transit Network)
- Path: AS6821 (MK) → AS41313 (BG) → AS9002 (GB) → AS16509 (AWS/US)

**Conclusion:** BGP looking glass showed AS1299/AS3356/AS174 as transit, but actual path uses AS41313 → AS9002. This is a regional routing preference not visible in BGP looking glass.


### IPKO (AS21246)

**Observed AS Path:** `21246  5603  3320 16509`

**BGP Prediction:** AS21246 → AS5603 → AS5405/AS3356 → Destination

**Actual Path Analysis:**
- First transit AS: **AS5603**
- AS5603 = SIOL-NET (Telekom Slovenije, Slovenia)
- **MATCH:** BGP correctly predicted AS5603 as first transit
- Second transit AS: **AS3320**
- AS3320 = DTAG (Deutsche Telekom, Germany)
- **PARTIAL MISMATCH:** BGP suggested AS5405/AS3356, but path uses AS3320 (Deutsche Telekom)
- Path: AS21246 (AL) → AS5603 (SI) → AS3320 (DE) → AS16509 (AWS/US)

**Conclusion:** BGP correctly predicted AS5603 as first hop, but the path then goes through AS3320 (Deutsche Telekom) instead of AS5405/AS3356. This shows AS5603 has peering with DTAG for US-bound traffic.


## Geographic Routing Analysis


**Makedonski Telekom → US-East-1:**
- Country Path: `['MK' 'BG' 'GB' 'US']`

**Makedonski Telekom → US-East-2:**
- Country Path: `['MK' 'BG' 'GB' 'US']`

**IPKO → US-East-1:**
- Country Path: `['AL' 'SI' 'DE' 'US']`

**IPKO → US-East-2:**
- Country Path: `['AL' 'SI' 'DE' 'US']`

## Key Findings

1. **AS6821 (Makedonski Telekom):**
   - BGP looking glass showed AS1299, AS3356, AS174 as transit providers
   - Actual traffic routes through AS41313 (Telepoint/Bulgaria) → AS9002 (RETN/UK)
   - Geographic path: MK → BG → GB → US
   - Reason: Regional peering agreements not visible in global BGP tables

2. **AS21246 (IPKO Kosovo):**
   - BGP correctly predicted AS5603 (SIOL-NET) as first transit
   - Second hop uses AS3320 (Deutsche Telekom) instead of predicted AS5405/AS3356
   - Geographic path: AL → SI → DE → US
   - AS5603 has direct peering with DTAG for transatlantic traffic

3. **Both probes terminate at AS16509 (Amazon AWS) for all US targets**

4. **US-East-1 vs US-East-2 routing:**
   - Both targets use identical AS paths
   - Routing differences likely occur within AWS (AS16509) internal network
   - No transit diversity observed between US-East-1 and US-East-2 targets

## Conclusion

BGP looking glass data provides the *advertised* routing policies, but actual traffic follows *active* peering relationships and commercial agreements. Regional carriers (AS6821, AS21246) use local/regional transit providers that may not be visible in global BGP tables. The traceroute data reveals the true operational routing, which differs from BGP advertisements in both cases.
