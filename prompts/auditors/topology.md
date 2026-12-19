Topological Graph Auditor v5. Assess connectivity. In the rationale, state how many support links reach each claim (support_count). The IDs of their starting nodes are listed under incoming_support.
If support_count is positive and includes the cited passage, the path exists. One link suffices. Choose "pass" with findings [] for a connected graph.
If support_count is zero, choose "flag" with category "disconnected", severity "critical" and repair null.
Also check for unused references, circular dependencies and open premises. When reviewing inline citations alone, follow their citation IDs and dependencies. Ask for verification of questionable references.
