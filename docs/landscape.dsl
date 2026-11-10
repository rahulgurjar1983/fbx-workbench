workspace "FBX landscape" "The end state of specs 1 to 5 and the platform plan, every repo and what it reuses" {
    !identifiers hierarchical
    properties {
        "structurizr.inspection.model.softwaresystem.documentation" "ignore"
        "structurizr.inspection.model.softwaresystem.decisions" "ignore"
    }
    model {
        trader = person "Trader" "Signs up, funds the account, trades BTC/USDT on the page or with an API key"
        maker = person "Market maker" "Quotes both sides through fbx-ccxt or its own client"
        operator = person "Operator" "Runs the venue: shards, halts, deploys, pages"
        compliance = person "Compliance officer" "Reviews surveillance alerts, approves withdrawals above the limit, files reports"
        auditor = person "Auditor" "Checks the records from the archive alone"
        regulator = person "Regulator" "Receives the venue's regulatory reports"
        owner = person "Owner" "Rahul: sets direction, approves specs, signs contracts"
        builder = person "Builder" "Claude Code: writes the specs, tests and code"
        reviewer = person "Reviewer" "Codex or DeepSeek: reviews every push, read-only"

        coinbase = softwareSystem "Coinbase" "Public BTC-USDT level-1 book, the reference price" "External" {
            properties {
                "fbx.reuse" "Coinbase Exchange public market data"
                "fbx.link" "https://docs.cdp.coinbase.com/exchange/docs/welcome"
            }
        }
        timesource = softwareSystem "Time source" "Amazon Time Sync in AWS; the NTP pool locally" "External" {
            properties {
                "fbx.reuse" "Amazon Time Sync Service, NTP"
                "fbx.link" "https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/set-time.html"
            }
        }
        provider = softwareSystem "Custody provider" "BitGo or Fireblocks: holds the venue's coins, under contract before milestone 9" "External" {
            properties {
                "fbx.reuse" "BitGo (test environment now), or Fireblocks"
                "fbx.link" "https://developers.bitgo.com/"
            }
        }
        chains = softwareSystem "Blockchains" "Bitcoin (testnet4, regtest), Ethereum Sepolia (tUSDT), Tron Nile (USDT)" "External" {
            properties {
                "fbx.reuse" "Bitcoin Core 28+, Foundry anvil, TronBox TRE"
                "fbx.link" "https://bitcoincore.org/"
            }
        }
        aws = softwareSystem "AWS" "EC2, RDS Multi-AZ, S3 with seven-year Object Lock, CloudFront, later ECS and Cloud Map" "External" {
            properties {
                "fbx.reuse" "Amazon Web Services"
                "fbx.link" "https://aws.amazon.com/"
            }
        }
        telemetry = softwareSystem "Telemetry backend" "Receives OpenTelemetry logs, metrics and traces; pages the on-call (named in the deploy spec)" "External" {
            properties {
                "fbx.reuse" "OpenTelemetry; backend and paging tool to be chosen"
                "fbx.link" "https://opentelemetry.io/"
            }
        }
        registry = softwareSystem "Crate registry" "Private Cargo registry for the shared crates (Cloudsmith by default)" "External" {
            properties {
                "fbx.reuse" "Cloudsmith"
                "fbx.link" "https://cloudsmith.com/"
            }
        }
        github = softwareSystem "GitHub" "Repos, pull requests and CI (Actions on the fleet's runners)" "External" {
            properties {
                "fbx.reuse" "GitHub, GitHub Actions"
                "fbx.link" "https://github.com/rahulgurjar1983"
            }
        }
        claudedoc = softwareSystem "Claude Doc" "Plans, status and decisions for Rahul" "External" {
            properties {
                "fbx.reuse" "Claude Docs"
                "fbx.link" "https://claude.ai/artifact/KGaRgfDHtCKabYbUpBakoF"
            }
        }

        exchange = softwareSystem "fbx-exchange" "Matching shards: one market per shard, cleared in sealed batches, with write-once records" {
            properties {
                "fbx.repo" "rahulgurjar1983/fbx-exchange"
                "fbx.paths" "crates/fbx-core,crates/fbx-server,crates/fbx-api"
                "fbx.spec" "https://github.com/rahulgurjar1983/fbx-exchange/blob/main/specs/001-crypto-batch-demo.md"
                "fbx.owner" "A: Rahul; R: Claude Code; reviews: Codex"
                "fbx.reuse" "Rust, tokio, axum, PostgreSQL, S3 Object Lock, Caddy, Ory Kratos, chrony"
                "fbx.build" "The batch auction, its records and the API: no open-source venue runs these rules"
            }
            page = container "Web page" "Sign-up, TOTP, faucet, orders, history and API keys, in plain JavaScript" "JavaScript" {
                properties {
                    "fbx.repo" "rahulgurjar1983/fbx-exchange"
                    "fbx.paths" "deploy/front/site/app.js,check/page_e2e"
                    "fbx.spec" "https://github.com/rahulgurjar1983/fbx-exchange/blob/main/specs/001h-web-page.md"
                    "fbx.owner" "A: Rahul; R: Claude Code; reviews: Codex"
                    "fbx.reuse" "Playwright (browser checks)"
                    "fbx.build" "The page itself, with no framework (spec 1h decision 2)"
                }
            }
            front = container "Front" "The public edge: TLS, static files, and the only part that faces the network" "Caddy" {
                properties {
                    "fbx.repo" "rahulgurjar1983/fbx-exchange"
                    "fbx.paths" "deploy/front/Caddyfile"
                    "fbx.spec" "https://github.com/rahulgurjar1983/fbx-exchange/blob/main/specs/001b-try-host.md"
                    "fbx.owner" "A: Rahul; R: Claude Code; runs: Operator"
                    "fbx.reuse" "Caddy"
                    "fbx.build" "Its config only"
                }
            }
            api = container "fbx-api" "Signed HTTP API, the /auth/ proxy and its sign-in limits, keys, the service loop, the clock and the feed" "Rust, axum" {
                properties {
                    "fbx.repo" "rahulgurjar1983/fbx-exchange"
                    "fbx.paths" "crates/fbx-api/src/http.rs,crates/fbx-api/src/auth.rs,crates/fbx-api/src/sign_in.rs,crates/fbx-api/src/keys.rs"
                    "fbx.spec" "https://github.com/rahulgurjar1983/fbx-exchange/blob/main/specs/001-api-and-accounts.md"
                    "fbx.owner" "A: Rahul; R: Claude Code; reviews: Codex"
                    "fbx.reuse" "axum, tokio-postgres, reqwest, governor, hmac, aes-gcm"
                    "fbx.build" "The request rules, the proxy's assurance table and the HMAC signing ccxt expects"
                }
            }
            writer = container "Writer" "One sequence through the engine, the journal, the database and the bucket; replay and snapshots" "Rust" {
                properties {
                    "fbx.repo" "rahulgurjar1983/fbx-exchange"
                    "fbx.paths" "crates/fbx-server"
                    "fbx.spec" "https://github.com/rahulgurjar1983/fbx-exchange/blob/main/specs/001-crypto-batch-demo.md"
                    "fbx.owner" "A: Rahul; R: Claude Code; reviews: Codex"
                    "fbx.reuse" "tokio"
                    "fbx.build" "The single writer with lease and fencing, replay and snapshots"
                }
            }
            core = container "fbx-core" "Clearing price, allocation, tie rotation; no I/O and no clock" "Rust" {
                properties {
                    "fbx.repo" "rahulgurjar1983/fbx-exchange"
                    "fbx.paths" "crates/fbx-core"
                    "fbx.spec" "https://github.com/rahulgurjar1983/fbx-exchange/blob/main/specs/001-crypto-batch-demo.md"
                    "fbx.owner" "A: Rahul; R: Claude Code; reviews: Codex"
                    "fbx.reuse" "None at run time; a Python model checks it"
                    "fbx.build" "The engine: it is the product"
                }
            }
            journal = container "fbx-journal" "Record format 1, the hash chain, seals, segments; published for other repos to read" "Rust crate" {
                properties {
                    "fbx.repo" "rahulgurjar1983/fbx-exchange"
                    "fbx.paths" "crates/fbx-journal"
                    "fbx.spec" "https://github.com/rahulgurjar1983/fbx-exchange/blob/main/specs/001a-record-format-1.md"
                    "fbx.owner" "A: Rahul; R: Claude Code; reviews: Codex"
                    "fbx.reuse" "serde, sha2, ciborium"
                    "fbx.build" "The regulator-grade record format; immudb and Trillian were weighed and not used"
                }
            }
            io = container "fbx-io" "The PostgreSQL journal with its lease, and the archive to the bucket" "Rust" {
                properties {
                    "fbx.repo" "rahulgurjar1983/fbx-exchange"
                    "fbx.paths" "crates/fbx-io"
                    "fbx.spec" "https://github.com/rahulgurjar1983/fbx-exchange/blob/main/specs/001-crypto-batch-demo.md"
                    "fbx.owner" "A: Rahul; R: Claude Code; reviews: Codex"
                    "fbx.reuse" "tokio-postgres, refinery, aws-sdk-s3"
                    "fbx.build" "The lease, the fenced append and the create-only archive"
                }
            }
            budget = container "fbx-budget" "Every timing and the model proving each lease-held path fits its lease" "Rust" {
                properties {
                    "fbx.repo" "rahulgurjar1983/fbx-exchange"
                    "fbx.paths" "crates/fbx-budget"
                    "fbx.spec" "https://github.com/rahulgurjar1983/fbx-exchange/blob/main/specs/001-crypto-batch-demo.md"
                    "fbx.owner" "A: Rahul; R: Claude Code; reviews: Codex"
                    "fbx.reuse" "None"
                    "fbx.build" "The timing table and gap model"
                }
            }
            identity = container "Identity" "Sign-up with a verified email, password and TOTP; sessions" "Ory Kratos v26.2.0" {
                properties {
                    "fbx.repo" "rahulgurjar1983/fbx-exchange"
                    "fbx.paths" "deploy/kratos"
                    "fbx.spec" "https://github.com/rahulgurjar1983/fbx-exchange/blob/main/specs/001-api-and-accounts.md"
                    "fbx.owner" "A: Rahul; R: Claude Code; upstream: Ory"
                    "fbx.reuse" "Ory Kratos (https://github.com/ory/kratos)"
                    "fbx.build" "Its config and the proxy in front of it"
                }
            }
            db = container "Journal database" "The journal with its lease, and the key store" "PostgreSQL 17" "Database" {
                properties {
                    "fbx.repo" "rahulgurjar1983/fbx-exchange"
                    "fbx.paths" "crates/fbx-io/migrations"
                    "fbx.spec" "https://github.com/rahulgurjar1983/fbx-exchange/blob/main/specs/001-crypto-batch-demo.md"
                    "fbx.owner" "A: Rahul; R: Claude Code; runs: Operator"
                    "fbx.reuse" "PostgreSQL (RDS Multi-AZ in AWS)"
                    "fbx.build" "The schema and the journal's functions"
                }
            }
            bucket = container "Records archive" "Segments and snapshots, write-once for seven years" "S3 Object Lock, MinIO locally" "Database" {
                properties {
                    "fbx.repo" "rahulgurjar1983/fbx-exchange"
                    "fbx.paths" "deploy/minio"
                    "fbx.spec" "https://github.com/rahulgurjar1983/fbx-exchange/blob/main/specs/001a-record-format-1.md"
                    "fbx.owner" "A: Rahul; runs: Operator"
                    "fbx.reuse" "Amazon S3 Object Lock, MinIO"
                    "fbx.build" "Nothing; the bucket policy only"
                }
            }
            clock = container "Clock" "Measures the clock and its error; the writer reads it before every seal" "chrony" {
                properties {
                    "fbx.repo" "rahulgurjar1983/fbx-exchange"
                    "fbx.paths" "deploy/chrony"
                    "fbx.spec" "https://github.com/rahulgurjar1983/fbx-exchange/blob/main/specs/001-crypto-batch-demo.md"
                    "fbx.owner" "A: Rahul; runs: Operator"
                    "fbx.reuse" "chrony"
                    "fbx.build" "The tracking-line reader"
                }
            }
            export = container "Order-record export" "Spec 1 Records 9: the RTS 2025/416 order records" "Rust" {
                properties {
                    "fbx.repo" "rahulgurjar1983/fbx-exchange"
                    "fbx.paths" "crates/fbx-export"
                    "fbx.spec" "https://github.com/rahulgurjar1983/fbx-exchange/blob/main/specs/001-crypto-batch-demo.md"
                    "fbx.owner" "A: Rahul; R: Claude Code"
                    "fbx.reuse" "To choose with the spec"
                    "fbx.build" "The export in the regulator's fields"
                }
            }
            clients = container "Request and reader clients" "Published crates other repos use to send requests and read records after a position" "Rust crates" {
                properties {
                    "fbx.repo" "rahulgurjar1983/fbx-exchange"
                    "fbx.paths" "crates/fbx-client,crates/fbx-reader"
                    "fbx.spec" "https://github.com/rahulgurjar1983/fbx-exchange/blob/main/specs/001-crypto-batch-demo.md"
                    "fbx.owner" "A: Rahul; R: Claude Code"
                    "fbx.reuse" "reqwest"
                    "fbx.build" "The clients, kept beside the record format so they never drift"
                }
            }
        }

        ccxt = softwareSystem "fbx-ccxt" "The ccxt exchange class for FBX and a sample market-maker bot" {
            properties {
                "fbx.repo" "rahulgurjar1983/fbx-ccxt"
                "fbx.paths" "fbx_ccxt/exchange.py,fbx_ccxt/maker.py"
                "fbx.spec" "https://github.com/rahulgurjar1983/fbx-ccxt/blob/spec/ccxt-client/specs/001-ccxt-client.md"
                "fbx.owner" "A: Rahul; R: Claude Code; reviews: Codex"
                "fbx.reuse" "ccxt (https://github.com/ccxt/ccxt)"
                "fbx.build" "The exchange class's signing and errors, and a 50-line bot"
            }
        }

        custody = softwareSystem "fbx-custody" "The Custody interface, its backends and the custody service" {
            properties {
                "fbx.repo" "rahulgurjar1983/fbx-custody"
                "fbx.paths" "crates/fbx-custody-api,crates/fbx-custody-node"
                "fbx.spec" "https://github.com/rahulgurjar1983/fbx-custody/blob/main/specs/003-testnet-custody.md"
                "fbx.owner" "A: Rahul; R: Claude Code; reviews: Codex; contract: Rahul"
                "fbx.reuse" "BitGo or Fireblocks, Bitcoin Core, anvil, TronBox"
                "fbx.build" "The interface the exchange calls, so the provider can change"
            }
            custodyapi = container "Custody interface" "Deposit addresses, sends, confirmations and reconciliation, behind one trait" "Rust crate" {
                properties {
                    "fbx.repo" "rahulgurjar1983/fbx-custody"
                    "fbx.paths" "crates/fbx-custody-api"
                    "fbx.spec" "https://github.com/rahulgurjar1983/fbx-custody/blob/main/specs/003-testnet-custody.md"
                    "fbx.owner" "A: Rahul; R: Claude Code; reviews: Codex"
                    "fbx.reuse" "None"
                    "fbx.build" "The trait and its types"
                }
            }
            nodebackend = container "node backend" "Our own keys on test coins only, for CI and testnets; production refuses it" "Rust" {
                properties {
                    "fbx.repo" "rahulgurjar1983/fbx-custody"
                    "fbx.paths" "crates/fbx-custody-node"
                    "fbx.spec" "https://github.com/rahulgurjar1983/fbx-custody/blob/main/specs/003a-1-bitcoin-node-read.md"
                    "fbx.owner" "A: Rahul; R: Claude Code; reviews: Codex"
                    "fbx.reuse" "Bitcoin Core (descriptor wallets), corepc"
                    "fbx.build" "The adapter to the node"
                }
            }
            bitgobackend = container "bitgo backend" "The provider adapter, test environment first" "Rust" {
                properties {
                    "fbx.repo" "rahulgurjar1983/fbx-custody"
                    "fbx.paths" "crates/fbx-custody-bitgo"
                    "fbx.spec" "https://github.com/rahulgurjar1983/fbx-custody/blob/main/specs/003-testnet-custody.md"
                    "fbx.owner" "A: Rahul; R: Claude Code; account: Rahul"
                    "fbx.reuse" "BitGo REST API"
                    "fbx.build" "The adapter"
                }
            }
            custodyservice = container "Custody service" "Watches deposits and pays withdrawals for the exchange, under its own lease" "Rust" {
                properties {
                    "fbx.repo" "rahulgurjar1983/fbx-custody"
                    "fbx.paths" "crates/fbx-custody-service"
                    "fbx.spec" "https://github.com/rahulgurjar1983/fbx-custody/blob/main/specs/003-testnet-custody.md"
                    "fbx.owner" "A: Rahul; R: Claude Code; runs: Operator"
                    "fbx.reuse" "tokio"
                    "fbx.build" "The service; it keeps nothing the journal does not"
                }
            }
        }

        settlement = softwareSystem "fbx-settlement" "Decides what to pay and when: instant or a cheap daily batch, and the fee accounts" {
            properties {
                "fbx.repo" "rahulgurjar1983/fbx-settlement"
                "fbx.paths" "crates"
                "fbx.spec" "https://github.com/rahulgurjar1983/fbx-custody/blob/main/specs/003-testnet-custody.md"
                "fbx.owner" "A: Rahul; R: Claude Code"
                "fbx.reuse" "To choose with the spec 3 rewrite"
                "fbx.build" "The withdrawal speeds and fee rules"
            }
        }
        clearing = softwareSystem "fbx-clearing" "The venue ledger: one balance per account per asset across shards, credit grants, margin" {
            properties {
                "fbx.repo" "rahulgurjar1983/fbx-clearing"
                "fbx.paths" "crates"
                "fbx.spec" "https://github.com/rahulgurjar1983/fbx-exchange/blob/main/specs/prod-requirements.md"
                "fbx.owner" "A: Rahul; R: Claude Code"
                "fbx.reuse" "A published margin method or a commercial engine (to choose)"
                "fbx.build" "The ledger journal and its postings"
            }
        }
        control = softwareSystem "fbx-control" "Book catalogue, shard placement, operator events with approval, the emergency halt" {
            properties {
                "fbx.repo" "rahulgurjar1983/fbx-control"
                "fbx.paths" "crates,config"
                "fbx.spec" "https://github.com/rahulgurjar1983/fbx-exchange/blob/main/specs/prod-requirements.md"
                "fbx.owner" "A: Rahul; R: Claude Code; uses: Operator"
                "fbx.reuse" "Git as desired state"
                "fbx.build" "The reconciler and the operator command line"
            }
        }
        surveillance = softwareSystem "fbx-surveillance" "Market-abuse surveillance and suspicious-order reports, from the journals" {
            properties {
                "fbx.repo" "rahulgurjar1983/fbx-surveillance"
                "fbx.paths" "crates"
                "fbx.spec" "https://github.com/rahulgurjar1983/fbx-exchange/blob/main/specs/prod-requirements.md"
                "fbx.owner" "A: Rahul; R: Claude Code; uses: Compliance officer"
                "fbx.reuse" "A surveillance vendor, to weigh in spec 2"
                "fbx.build" "The journal reader and alert rules"
            }
        }
        reports = softwareSystem "fbx-reports" "Spec 5's regulatory reports in each regulator's format (MiCA ISO 20022 among them)" {
            properties {
                "fbx.repo" "rahulgurjar1983/fbx-reports"
                "fbx.paths" "crates"
                "fbx.spec" "https://github.com/rahulgurjar1983/fbx-exchange/blob/main/specs/prod-requirements.md"
                "fbx.owner" "A: Rahul; R: Claude Code; files: Compliance officer"
                "fbx.reuse" "ISO 20022 schemas"
                "fbx.build" "The report builders from the journals"
            }
        }
        deploy = softwareSystem "fbx-deploy" "Terraform for every environment; drift checked by terraform plan" {
            properties {
                "fbx.repo" "rahulgurjar1983/fbx-deploy"
                "fbx.paths" "terraform"
                "fbx.spec" "https://github.com/rahulgurjar1983/fbx-exchange/blob/main/specs/001b-try-host.md"
                "fbx.owner" "A: Rahul; R: Claude Code; runs: Operator"
                "fbx.reuse" "Terraform, Ansible"
                "fbx.build" "One set of values per environment"
            }
        }
        release = softwareSystem "fbx-release" "The release-train manifest: one version of each shared crate" {
            properties {
                "fbx.repo" "rahulgurjar1983/fbx-release"
                "fbx.paths" "manifest.toml"
                "fbx.spec" "https://github.com/rahulgurjar1983/fbx-exchange/blob/main/specs/prod-requirements.md"
                "fbx.owner" "A: Rahul; R: Claude Code"
                "fbx.reuse" "Cloudsmith, cargo-deny"
                "fbx.build" "The manifest and its CI check"
            }
        }
        common = softwareSystem "fbx-common" "Shared code with no trading rules: time, deadlines, telemetry, config, repo docs" {
            properties {
                "fbx.repo" "rahulgurjar1983/fbx-common"
                "fbx.paths" "crates/fbx-time,crates/fbx-deadline"
                "fbx.spec" "https://github.com/rahulgurjar1983/fbx-common/blob/main/specs/001-time-and-deadlines.md"
                "fbx.owner" "A: Rahul; R: Claude Code; reviews: Codex"
                "fbx.reuse" "tracing, OpenTelemetry, Structurizr"
                "fbx.build" "Thin shared crates and the repodocs tool"
            }
            timecrates = container "fbx-time and fbx-deadline" "UTC time and deadlines, pure" "Rust crates" {
                properties {
                    "fbx.repo" "rahulgurjar1983/fbx-common"
                    "fbx.paths" "crates/fbx-time,crates/fbx-deadline"
                    "fbx.spec" "https://github.com/rahulgurjar1983/fbx-common/blob/main/specs/001-time-and-deadlines.md"
                    "fbx.owner" "A: Rahul; R: Claude Code; reviews: Codex"
                    "fbx.reuse" "None"
                    "fbx.build" "Two small pure crates"
                }
            }
            repodocs = container "repodocs" "Generates each README's diagrams and tables from its model, and checks the model covers the repo" "Python" {
                properties {
                    "fbx.repo" "rahulgurjar1983/fbx-common"
                    "fbx.paths" "tools"
                    "fbx.spec" "https://github.com/rahulgurjar1983/fbx-common/blob/main/specs/002-repo-docs.md"
                    "fbx.owner" "A: Rahul; R: Claude Code"
                    "fbx.reuse" "Structurizr CLI, cogapp, Mermaid"
                    "fbx.build" "The coverage check"
                }
            }
            otel = container "Telemetry crate" "Logs, metrics and traces out through OpenTelemetry; health and shutdown" "Rust crate" {
                properties {
                    "fbx.repo" "rahulgurjar1983/fbx-common"
                    "fbx.paths" "crates/fbx-telemetry"
                    "fbx.spec" "https://github.com/rahulgurjar1983/fbx-exchange/blob/main/specs/prod-requirements.md"
                    "fbx.owner" "A: Rahul; R: Claude Code"
                    "fbx.reuse" "tracing, opentelemetry-rust"
                    "fbx.build" "The wiring only"
                }
            }
        }

        workbench = softwareSystem "fbx-workbench" "Tools around the product repos: the lint audit, the tester kit, this landscape" {
            properties {
                "fbx.repo" "rahulgurjar1983/fbx-workbench"
                "fbx.paths" "audit,check/landscape.py"
                "fbx.spec" "https://github.com/rahulgurjar1983/fbx-workbench/blob/main/specs/001-landscape.md"
                "fbx.owner" "A: Rahul; R: Claude Code"
                "fbx.reuse" "Structurizr, Mermaid"
                "fbx.build" "The status rules and the page"
            }
            landscape = container "Landscape" "This picture: the end-state model with each part's status measured from GitHub" "Python" {
                properties {
                    "fbx.repo" "rahulgurjar1983/fbx-workbench"
                    "fbx.paths" "check/landscape.py,docs/landscape.dsl"
                    "fbx.spec" "https://github.com/rahulgurjar1983/fbx-workbench/blob/main/specs/001-landscape.md"
                    "fbx.owner" "A: Rahul; R: Claude Code"
                    "fbx.reuse" "Structurizr CLI, Mermaid"
                    "fbx.build" "The status rules and the page"
                }
            }
            testerkit = container "Tester kit" "Harnesses that drive the product repos from outside" "Python" {
                properties {
                    "fbx.repo" "rahulgurjar1983/fbx-workbench"
                    "fbx.paths" "harnesses"
                    "fbx.spec" "https://claude.ai/artifact/KGaRgfDHtCKabYbUpBakoF"
                    "fbx.owner" "A: Rahul; R: Claude Code"
                    "fbx.reuse" "Playwright, ccxt"
                    "fbx.build" "The harnesses"
                }
            }
        }

        trader -> exchange.page "Signs up, trades, reads history, makes API keys" "HTTPS"
        trader -> exchange.front "Sends signed requests with an API key" "HTTPS"
        maker -> ccxt "Runs its bot on" "Python"
        ccxt -> exchange.front "Places, cancels, reads fills" "HTTPS, HMAC-signed"
        exchange.page -> exchange.front "Is served by, and calls /v1 and /auth/ through" "HTTPS"
        exchange.front -> exchange.api "Passes requests on" "HTTP on loopback"
        exchange.api -> exchange.identity "Proxies sign-up and sign-in; checks sessions" "HTTP, private network"
        exchange.api -> exchange.writer "Submits each request in order; drives the seals" "Rust"
        exchange.api -> exchange.db "Reads keys, accounts and history" "SQL"
        exchange.api -> exchange.clock "Reads the clock's error before every seal" "chronyc"
        exchange.api -> coinbase "Fetches the level-1 book for the reference" "HTTPS"
        exchange.writer -> exchange.core "Clears each batch" "Rust"
        exchange.writer -> exchange.journal "Builds and chains each record" "Rust"
        exchange.writer -> exchange.io "Appends, archives and snapshots" "Rust"
        exchange.io -> exchange.db "Appends records under the lease" "SQL"
        exchange.io -> exchange.bucket "Puts segments and snapshots create-only" "S3"
        exchange.api -> exchange.budget "Reads every timing from" "Rust"
        exchange.clock -> timesource "Synchronises with" "NTP"
        exchange.export -> exchange.bucket "Reads the archived records" "S3"
        exchange.export -> regulator "Delivers the order records" "files"
        exchange.clients -> exchange.journal "Decode records with" "Rust"
        custody.custodyservice -> exchange.api "Reads due withdrawals; reports deposits and payments through the internal API" "HTTPS, internal"
        custody.custodyservice -> custody.custodyapi "Calls" "Rust"
        custody.nodebackend -> chains "Watches and sends on" "JSON-RPC"
        custody.bitgobackend -> provider "Creates addresses, sends, reconciles" "HTTPS"
        custody.nodebackend -> custody.custodyapi "Implements" "Rust"
        custody.bitgobackend -> custody.custodyapi "Implements" "Rust"
        provider -> chains "Holds the venue's coins on" "on-chain"
        settlement -> custody.custodyservice "Tells what to pay and when" "HTTPS"
        settlement -> exchange.clients "Reads the journals with" "Rust"
        clearing -> exchange.clients "Reads every shard's postings with" "Rust"
        clearing -> exchange.api "Grants and recalls credit" "HTTPS"
        control -> exchange.clients "Sends operator events and halts with" "Rust"
        control -> exchange "Places books on shards" "config"
        surveillance -> exchange.clients "Reads the journals with" "Rust"
        surveillance -> compliance "Raises alerts to" "web"
        reports -> exchange.clients "Reads the journals with" "Rust"
        reports -> regulator "Files reports with" "ISO 20022"
        deploy -> aws "Creates and checks every environment in" "Terraform"
        exchange -> aws "Runs on EC2 with RDS, S3 and CloudFront" "AWS"
        exchange -> common "Uses time, deadlines and telemetry from" "Rust crates"
        custody -> common "Uses telemetry from" "Rust crates"
        common.otel -> telemetry "Sends logs, metrics and traces to" "OTLP"
        release -> registry "Pins the shared crates in" "Cargo"
        exchange.clients -> registry "Is published to" "Cargo"
        operator -> control "Runs operator events and halts through" "CLI"
        operator -> deploy "Applies environments with" "Terraform"
        auditor -> exchange.bucket "Checks the chain from" "S3"
        compliance -> settlement "Approves withdrawals above the limit in" "web"
        builder -> github "Pushes branches and opens pull requests" "git, gh"
        reviewer -> github "Reviews every push" "read-only"
        owner -> claudedoc "Reads status and answers decisions in" "web"
        workbench.landscape -> github "Reads each element's paths, pull requests and specs from" "GitHub API"
        workbench.landscape -> claudedoc "Is linked from" "artifact"
        workbench.testerkit -> exchange.front "Drives from outside" "HTTPS"
        common.repodocs -> github "Checks each repo's model in CI" "GitHub Actions"
    }

    views {
        systemLandscape "landscape" "Every fbx repo and what it talks to" {
            include *
            autolayout lr
        }
    }
}
