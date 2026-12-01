# Documentation KubeDB : Opérateur, MySQL et MariaDB (v2026.11.15)

Documentation technique francophone pour installer et exploiter l'opérateur
KubeDB (`v2026.11.15`), le moteur **MySQL** et le moteur **MariaDB** sur
Kubernetes (`>= 1.26.0-0`).

## Portail documentaire

Accédez directement au [portail principal](docs/index.md) ou sélectionnez la
section adaptée à votre objectif :

| Section | Usage | Accès |
| :--- | :--- | :--- |
| **Tutoriels** | Découvrir l'opérateur, MySQL et MariaDB en bac à sable (7 ateliers) | [docs/01-tutoriels](docs/01-tutoriels/index.md) |
| **Guides pratiques** | Exécuter une procédure d'installation, exploitation ou astreinte (35 guides) | [docs/02-guides-pratiques](docs/02-guides-pratiques/index.md) |
| **Référence** | Consulter les CRD, valeurs Helm, métriques, ports et CLI (16 fiches) | [docs/03-reference](docs/03-reference/index.md) |
| **Explications** | Comprendre l'architecture, les compromis et les ADR (13 analyses) | [docs/04-explications](docs/04-explications/index.md) |

## Périmètre couvert dans v2026.11.15

- **Opérateur KubeDB unifié :** déploiement du chart OCI
  `oci://ghcr.io/appscode-charts/kubedb` via Helm 3, YAML, environnement
  air-gapped, ArgoCD, FluxCD ou OpenShift, avec filtrage
  `global.featureGates.MySQL` et `global.featureGates.MariaDB`.
- **Licences, sécurité et supervision opérateur :** gestion des licences
  (`global.license` et `license-proxyserver` `v2026.2.16`), politiques réseau
  `global.networkPolicy` (`kubernetes` ou `cilium`), métriques `:8443/metrics`
  et plugin CLI `kubectl dba` (`v0.69.0`).
- **Opérateur MySQL (`v0.62.0`) :** catalogue jusqu'à `9.7.1`, topologies
  Group Replication, InnoDB Cluster et Semi-Sync, CRD `MySQLDatabase`
  (`kubedb-schema-manager` + KubeVault) et RBAC personnalisé.
- **Opérateur MariaDB (`v0.53.0`) :** 15 versions jusqu'à `12.3.2`, épinglage
  LTS `11.8.5` pour MaxScale, Galera distribué OCM, autoscaling stockage
  `storage-metrics-server`, `spec.configuration.restart: auto`, KubeStash,
  PITR `MariaDBArchiver`, Panopticon `v2026.4.30` et Grafana `v2026.6.12`.
- **Courier (`v0.9.0`) et Supervisor (`v2026.2.16`) :** branchement
  Copy-on-Write sur Ceph RBD (local et OCM multi-cluster), migration CDC
  (`MySQLMigration` / `MariaDBMigration`) et recommandations gouvernées par
  `MaintenanceWindow` et `ApprovalPolicy`.

## Prévisualisation et validation locale

Installez les dépendances MkDocs et lancez le serveur local :

```bash
pip install mkdocs-material mike pytest pyyaml
mkdocs serve
```

Exécutez la chaîne de vérification complète avant toute contribution :

```bash
mkdocs build --strict
npx --yes markdownlint-cli2 "docs/**/*.md" "README.md"
pytest -v
```
