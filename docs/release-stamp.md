# Pacific release stamps

Update the footer BUILD, every index cache key and the README current build together. Use the Pacific date in MMDDYYYY format. The first release on that date has suffix .1. Each subsequent release increments the published counter by one.

PR validation uses the head commit's committer instant, so rerunning CI after midnight gives the same result. For publication the authoritative release instant is the serialized Pages deploy job's authorization immediately before submitting to Pages. The job reads the existing production footer constant with a unique cache key. A delayed new release must match the Pacific date at authorization and the next published counter. If the live stamp cannot be established, the deployment stops. Existing stamped artifacts and administrative rebuilds can be republished unchanged on later dates.

After a midnight rejection, refresh the three stamp locations for the new Pacific day and rerun release review. Check the live footer and deployment history before preparing another release after a failed or superseded run.
