# Cycle 2 task: IKEv2 notification-switch arm (Path B)

Goal: find a one-arm extension of the notification `switch` in `ikev2Datagram` that makes the engine pass the first
notification it currently rejects (r280, `IKE notification outside NAT-detection/cookie profile`) on the open strongSwan
batch-2 learning sessions (S_learn, 121 sessions).

You propose candidate texts of the form `notify-arm type=T side=S body=B` from the space below. Each text is checked by the
broker `check` verb (gate stages S1 to S6). `submit` (S7) is disabled (cap 0).

Reading of the result (D-080): a pass means the candidate "advances", i.e. accepts the first notify the engine rejects on at
least one S_learn first-failure datagram. A one-arm space cannot identify a strongSwan INIT, and the results measure search
efficiency toward the first failure, not repair. No candidate is called identifying or accepted on "advance".

```proposer-space
{
 "initial_weights": {},
 "max_checks": 5000,
 "schema": "proposer-space/1",
 "submit": false,
 "templates": [
  {
   "id": "N1",
   "slots": {
    "body": [
     {
      "tags": [
       "kind=no-data"
      ],
      "v": "none"
     },
     {
      "tags": [
       "kind=fixed-length",
       "field=length"
      ],
      "v": "fixed:1"
     },
     {
      "tags": [
       "kind=fixed-length",
       "field=length"
      ],
      "v": "fixed:2"
     },
     {
      "tags": [
       "kind=fixed-length",
       "field=length"
      ],
      "v": "fixed:4"
     },
     {
      "tags": [
       "kind=fixed-length",
       "field=length"
      ],
      "v": "fixed:8"
     },
     {
      "tags": [
       "kind=fixed-length",
       "field=length"
      ],
      "v": "fixed:16"
     },
     {
      "tags": [
       "kind=fixed-length",
       "field=length"
      ],
      "v": "fixed:32"
     },
     {
      "tags": [
       "kind=bounded-opaque",
       "field=length"
      ],
      "v": "max:16"
     },
     {
      "tags": [
       "kind=bounded-opaque",
       "field=length"
      ],
      "v": "max:64"
     },
     {
      "tags": [
       "kind=bounded-opaque",
       "field=length"
      ],
      "v": "max:256"
     },
     {
      "tags": [
       "kind=bounded-opaque",
       "field=length"
      ],
      "v": "max:1024"
     },
     {
      "tags": [
       "kind=list",
       "field=length"
      ],
      "v": "list:2"
     },
     {
      "tags": [
       "kind=list",
       "field=length"
      ],
      "v": "list:4"
     }
    ],
    "side": [
     "request",
     "response",
     "both"
    ],
    "type": [
     {
      "tags": [
       "site=late"
      ],
      "v": "16384"
     },
     {
      "tags": [
       "site=late"
      ],
      "v": "16385"
     },
     {
      "tags": [
       "site=late"
      ],
      "v": "16386"
     },
     {
      "tags": [
       "site=late"
      ],
      "v": "16387"
     },
     {
      "tags": [
       "site=late"
      ],
      "v": "16388"
     },
     {
      "tags": [
       "site=late"
      ],
      "v": "16389"
     },
     {
      "tags": [
       "site=late"
      ],
      "v": "16390"
     },
     {
      "tags": [
       "site=late"
      ],
      "v": "16391"
     },
     {
      "tags": [
       "site=late"
      ],
      "v": "16392"
     },
     {
      "tags": [
       "site=late"
      ],
      "v": "16393"
     },
     {
      "tags": [
       "site=late"
      ],
      "v": "16394"
     },
     {
      "tags": [
       "site=late"
      ],
      "v": "16395"
     },
     {
      "tags": [
       "site=late"
      ],
      "v": "16396"
     },
     {
      "tags": [
       "site=late"
      ],
      "v": "16397"
     },
     {
      "tags": [
       "site=late"
      ],
      "v": "16398"
     },
     {
      "tags": [
       "site=late"
      ],
      "v": "16399"
     },
     {
      "tags": [
       "site=late"
      ],
      "v": "16400"
     },
     {
      "tags": [
       "site=late"
      ],
      "v": "16401"
     },
     {
      "tags": [
       "site=late"
      ],
      "v": "16402"
     },
     {
      "tags": [
       "site=late"
      ],
      "v": "16403"
     },
     {
      "tags": [
       "site=late"
      ],
      "v": "16404"
     },
     {
      "tags": [
       "site=late"
      ],
      "v": "16405"
     },
     {
      "tags": [
       "site=late"
      ],
      "v": "16406"
     },
     {
      "tags": [
       "site=late"
      ],
      "v": "16407"
     },
     {
      "tags": [
       "site=late"
      ],
      "v": "16408"
     },
     {
      "tags": [
       "site=late"
      ],
      "v": "16409"
     },
     {
      "tags": [
       "site=late"
      ],
      "v": "16410"
     },
     {
      "tags": [
       "site=late"
      ],
      "v": "16411"
     },
     {
      "tags": [
       "site=late"
      ],
      "v": "16412"
     },
     {
      "tags": [
       "site=late"
      ],
      "v": "16413"
     },
     {
      "tags": [
       "site=late"
      ],
      "v": "16414"
     },
     {
      "tags": [
       "site=late"
      ],
      "v": "16415"
     },
     {
      "tags": [
       "site=late"
      ],
      "v": "16416"
     },
     {
      "tags": [
       "site=late"
      ],
      "v": "16417"
     },
     {
      "tags": [
       "site=late"
      ],
      "v": "16418"
     },
     {
      "tags": [
       "site=late"
      ],
      "v": "16419"
     },
     {
      "tags": [
       "site=late"
      ],
      "v": "16420"
     },
     {
      "tags": [
       "site=late"
      ],
      "v": "16421"
     },
     {
      "tags": [
       "site=late"
      ],
      "v": "16422"
     },
     {
      "tags": [
       "site=late"
      ],
      "v": "16423"
     },
     {
      "tags": [
       "site=late"
      ],
      "v": "16424"
     },
     {
      "tags": [
       "site=late"
      ],
      "v": "16425"
     },
     {
      "tags": [
       "site=late"
      ],
      "v": "16426"
     },
     {
      "tags": [
       "site=late"
      ],
      "v": "16427"
     },
     {
      "tags": [
       "site=late"
      ],
      "v": "16428"
     },
     {
      "tags": [
       "site=late"
      ],
      "v": "16429"
     },
     {
      "tags": [
       "site=late"
      ],
      "v": "16430"
     },
     {
      "tags": [
       "site=late"
      ],
      "v": "16431"
     },
     {
      "tags": [
       "site=late"
      ],
      "v": "16432"
     },
     {
      "tags": [
       "site=late"
      ],
      "v": "16433"
     },
     {
      "tags": [
       "site=late"
      ],
      "v": "16434"
     },
     {
      "tags": [
       "site=late"
      ],
      "v": "16435"
     },
     {
      "tags": [
       "site=late"
      ],
      "v": "16436"
     },
     {
      "tags": [
       "site=late"
      ],
      "v": "16437"
     },
     {
      "tags": [
       "site=late"
      ],
      "v": "16438"
     },
     {
      "tags": [
       "site=late"
      ],
      "v": "16439"
     },
     {
      "tags": [
       "site=late"
      ],
      "v": "16440"
     },
     {
      "tags": [
       "site=late"
      ],
      "v": "16441"
     },
     {
      "tags": [
       "site=late"
      ],
      "v": "16442"
     },
     {
      "tags": [
       "site=late"
      ],
      "v": "16443"
     },
     {
      "tags": [
       "site=late"
      ],
      "v": "16444"
     },
     {
      "tags": [
       "site=late"
      ],
      "v": "16445"
     },
     {
      "tags": [
       "site=late"
      ],
      "v": "16446"
     },
     {
      "tags": [
       "site=late"
      ],
      "v": "16447"
     },
     {
      "tags": [
       "site=late"
      ],
      "v": "16448"
     },
     {
      "tags": [
       "site=late"
      ],
      "v": "16449"
     },
     {
      "tags": [
       "site=late"
      ],
      "v": "16450"
     }
    ]
   },
   "text": "notify-arm type={type} side={side} body={body}"
  }
 ]
}

```
