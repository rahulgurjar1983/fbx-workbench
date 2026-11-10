workspace "fbx-workbench" "Code that tests the FBX product repos from the outside" {
    properties {
        "structurizr.inspection.model.softwaresystem.documentation" "ignore"
        "structurizr.inspection.model.softwaresystem.decisions" "ignore"
    }
    configuration {
        scope softwaresystem
    }
    model {
        owner = person "Owner" "Rahul: sets direction, approves specs, reviews each milestone"
        builder = person "Builder" "Claude Code: writes the specs, tests and code, and runs the checks"
        reviewer = person "Reviewer" "Codex or DeepSeek: reviews every push adversarially, read-only"

        oldrepo = softwareSystem "fbatchex" "The old repo, read-only, audited at commit 4e8756c61" "External"
        products = softwareSystem "FBX product repos" "fbx-exchange and fbx-ccxt, which the tester kit's harnesses will drive" "External"
        claudedoc = softwareSystem "Claude Doc" "FBX Restart: Spec 1 and Proposal; holds the plans, the tester kit and the audit tab" "External"
        github = softwareSystem "GitHub" "Hosts the repo, its runs and their artifacts" "External"
        structurizr = softwareSystem "Structurizr" "The C4 model tool, run as a pinned Docker image" "External"

        workbench = softwareSystem "fbx-workbench" "Harnesses and audits that test the product repos from outside; nothing here ships" {
            audit = container "Lint audit" "Runs clippy with the lint patch over the old repo and counts the findings" "GitHub Actions, Python" {
                properties {
                    "ci" "audit"
                    "patterns" "Reproducible audit: the run pins the old commit, uses that commit's own toolchain and lock file, and keeps its output as a run artifact, not in git"
                }
            }
            landscape = container "Landscape" "check/landscape.py: the end state of every repo in docs/landscape.dsl, each part's status measured from GitHub, rendered as one page that the fbx-landscape skill publishes" "Python" {
                properties {
                    "ci" "docs"
                    "patterns" "Measured status: a part's status comes from the paths and pull requests it names on GitHub, never typed by hand"
                }
            }
            ci = container "Docs check" "check/repodocs.py: regenerates this README from docs/workspace.dsl and docs/raci.toml, and fails if it is stale or misses part of the repo" "GitHub Actions, Python" {
                properties {
                    "ci" "docs"
                    "patterns" "Docs as code: the model and the RACI are files, and the README is generated from them"
                }
            }
        }

        audit -> oldrepo "Checks out, with a 7-day read-only token" "git"
        landscape -> github "Reads each part's paths, open pull requests and specs" "GitHub API"
        landscape -> structurizr "Validates and exports docs/landscape.dsl with" "Docker"
        landscape -> claudedoc "Is published as an artifact linked from" "claude.ai"
        builder -> landscape "Refreshes with the fbx-landscape skill" "Claude Code skill"
        audit -> github "Keeps clippy-diagnostics.json.gz and counts.txt as an artifact" "actions/upload-artifact"
        builder -> audit "Starts by hand" "gh workflow run"
        builder -> claudedoc "Writes the audit numbers into" "Claude Docs"
        builder -> products "Will test from outside, through the tester kit" "harnesses"
        owner -> claudedoc "Reads and steers" "web"
        reviewer -> github "Reads each push and reports findings" "read-only"
        github -> ci "Runs on each pull request and main push" "GitHub Actions"
        ci -> structurizr "Validates the model and exports the diagrams with" "Docker"
    }

    views {
        systemContext workbench "context" "What the workbench touches, and who uses it" {
            include *
            include owner reviewer products claudedoc
            autolayout lr
        }
        container workbench "containers" "What runs here" {
            include *
            autolayout lr
        }
        dynamic workbench "audit" "One lint audit run, step by step" {
            builder -> audit "Starts the run"
            audit -> oldrepo "Checks out the pinned commit with the read token"
            audit -> github "Keeps the diagnostics and the counts"
            autolayout lr
        }
        styles {
            element "External" {
                background #eeeeee
            }
        }
    }
}
