import test from 'node:test';
import assert from 'node:assert/strict';
import {reviewVisualPlan} from '../../core/role-router/visual-delivery-gate.mjs';
const cases=[
  [
    "complete record",
    {
      "required": true,
      "assessment": {
        "decision": "needed",
        "reason": "spatial distribution"
      },
      "documentVersion": "doc-1",
      "scopeRevision": 1,
      "visuals": [
        {
          "id": "m1",
          "type": "map",
          "title": "Verified locations",
          "objectiveId": "o1",
          "sectionId": "s1",
          "proposalVersion": "p1",
          "decision": {
            "status": "approved",
            "proposalVersion": "p1",
            "documentVersion": "doc-1",
            "scopeRevision": 1
          },
          "status": "delivered",
          "artifact": {
            "path": "map.png",
            "sha256": "synthetic-hash",
            "method": "point distribution",
            "provenance": "synthetic data",
            "engine": "test",
            "dataIds": [
              "d1"
            ],
            "crs": "EPSG:4326",
            "units": "degrees"
          },
          "linkage": {
            "captionTitle": "Verified locations",
            "number": "1",
            "bodyReference": "see map 1",
            "discussionLocator": "s1:p2",
            "sectionId": "s1",
            "indexLocator": "list:1",
            "printedPage": "2"
          },
          "indexRequired": true,
          "qa": {
            "dataChecked": true,
            "rendered": true,
            "evidenceLocator": "synthetic render",
            "documentVersion": "doc-1"
          }
        }
      ]
    },
    "PASS"
  ],
  [
    "orphan visual",
    {
      "required": true,
      "assessment": {
        "decision": "needed",
        "reason": "spatial distribution"
      },
      "documentVersion": "doc-1",
      "scopeRevision": 1,
      "visuals": [
        {
          "id": "m1",
          "type": "map",
          "title": "Verified locations",
          "objectiveId": "o1",
          "sectionId": "s1",
          "proposalVersion": "p1",
          "decision": {
            "status": "approved",
            "proposalVersion": "p1",
            "documentVersion": "doc-1",
            "scopeRevision": 1
          },
          "status": "delivered",
          "artifact": {
            "path": "map.png",
            "sha256": "synthetic-hash",
            "method": "point distribution",
            "provenance": "synthetic data",
            "engine": "test",
            "dataIds": [
              "d1"
            ],
            "crs": "EPSG:4326",
            "units": "degrees"
          },
          "linkage": {
            "captionTitle": "Verified locations",
            "number": "1",
            "bodyReference": "",
            "discussionLocator": "s1:p2",
            "sectionId": "s1",
            "indexLocator": "list:1",
            "printedPage": "2"
          },
          "indexRequired": true,
          "qa": {
            "dataChecked": true,
            "rendered": true,
            "evidenceLocator": "synthetic render",
            "documentVersion": "doc-1"
          }
        }
      ]
    },
    "FAIL"
  ],
  [
    "renamed proposal",
    {
      "required": true,
      "assessment": {
        "decision": "needed",
        "reason": "spatial distribution"
      },
      "documentVersion": "doc-1",
      "scopeRevision": 1,
      "visuals": [
        {
          "id": "m1",
          "type": "map",
          "title": "Verified locations",
          "objectiveId": "o1",
          "sectionId": "s1",
          "proposalVersion": "p2",
          "decision": {
            "status": "approved",
            "proposalVersion": "p1",
            "documentVersion": "doc-1",
            "scopeRevision": 1
          },
          "status": "delivered",
          "artifact": {
            "path": "map.png",
            "sha256": "synthetic-hash",
            "method": "point distribution",
            "provenance": "synthetic data",
            "engine": "test",
            "dataIds": [
              "d1"
            ],
            "crs": "EPSG:4326",
            "units": "degrees"
          },
          "linkage": {
            "captionTitle": "Verified locations",
            "number": "1",
            "bodyReference": "see map 1",
            "discussionLocator": "s1:p2",
            "sectionId": "s1",
            "indexLocator": "list:1",
            "printedPage": "2"
          },
          "indexRequired": true,
          "qa": {
            "dataChecked": true,
            "rendered": true,
            "evidenceLocator": "synthetic render",
            "documentVersion": "doc-1"
          }
        }
      ]
    },
    "PARTIAL"
  ],
  [
    "missing data blocked",
    {
      "required": true,
      "assessment": {
        "decision": "needed",
        "reason": "spatial distribution"
      },
      "documentVersion": "doc-1",
      "scopeRevision": 1,
      "visuals": [
        {
          "id": "m1",
          "type": "map",
          "title": "Verified locations",
          "objectiveId": "o1",
          "sectionId": "s1",
          "proposalVersion": "p1",
          "decision": {
            "status": "approved",
            "proposalVersion": "p1",
            "documentVersion": "doc-1",
            "scopeRevision": 1
          },
          "status": "blocked",
          "artifact": {
            "path": "map.png",
            "sha256": "synthetic-hash",
            "method": "point distribution",
            "provenance": "synthetic data",
            "engine": "test",
            "dataIds": [
              "d1"
            ],
            "crs": "EPSG:4326",
            "units": "degrees"
          },
          "linkage": {
            "captionTitle": "Verified locations",
            "number": "1",
            "bodyReference": "see map 1",
            "discussionLocator": "s1:p2",
            "sectionId": "s1",
            "indexLocator": "list:1",
            "printedPage": "2"
          },
          "indexRequired": true,
          "qa": {
            "dataChecked": true,
            "rendered": true,
            "evidenceLocator": "synthetic render",
            "documentVersion": "doc-1"
          },
          "reason": "No verified CRS",
          "remedy": "Request CRS"
        }
      ]
    },
    "BLOCKED"
  ],
  [
    "no planning",
    {
      "required": true,
      "assessment": null,
      "documentVersion": "doc-1",
      "scopeRevision": 1,
      "visuals": []
    },
    "FAIL"
  ],
  [
    "declined",
    {
      "required": true,
      "assessment": {
        "decision": "needed",
        "reason": "spatial distribution"
      },
      "documentVersion": "doc-1",
      "scopeRevision": 1,
      "visuals": [
        {
          "id": "m1",
          "type": "map",
          "title": "Verified locations",
          "objectiveId": "o1",
          "sectionId": "s1",
          "proposalVersion": "p1",
          "decision": {
            "status": "declined",
            "proposalVersion": "p1",
            "documentVersion": "doc-1",
            "scopeRevision": 1
          },
          "status": "not-run",
          "artifact": {
            "path": "map.png",
            "sha256": "synthetic-hash",
            "method": "point distribution",
            "provenance": "synthetic data",
            "engine": "test",
            "dataIds": [
              "d1"
            ],
            "crs": "EPSG:4326",
            "units": "degrees"
          },
          "linkage": {
            "captionTitle": "Verified locations",
            "number": "1",
            "bodyReference": "see map 1",
            "discussionLocator": "s1:p2",
            "sectionId": "s1",
            "indexLocator": "list:1",
            "printedPage": "2"
          },
          "indexRequired": true,
          "qa": {
            "dataChecked": true,
            "rendered": true,
            "evidenceLocator": "synthetic render",
            "documentVersion": "doc-1"
          },
          "reason": "User declined"
        }
      ]
    },
    "PASS"
  ],
  [
    "no need narrow",
    {
      "required": false,
      "visuals": []
    },
    "PASS"
  ]
];
for(const [name,input,expected] of cases)test(name,()=>assert.equal(reviewVisualPlan(input).status,expected));
