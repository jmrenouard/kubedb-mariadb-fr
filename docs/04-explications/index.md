# Architecture et explications

Cette section présente le fonctionnement interne de KubeDB MariaDB
`v2026.11.15`, les arbitrages d'architecture et les boucles de contrôle.

## Vue d'architecture

| Document | Périmètre couvert |
| :--- | :--- |
| [Cycle de vie et architecture de sécurité](vue-architecture/cycle-de-vie-kubedb-mariadb.md) | Opérateur KubeDB, ressources gérées, TLS `cert-manager` et `RotateAuth` |
| [Topologies de clustering et multi-cluster](vue-architecture/topologies-clustering-et-distribue.md) | Galera `wsrep`, MaxScale `MariaDBReplication`, bascule et OCM/KubeSlice |
| [Sauvegarde, reprise PITR et branchement](vue-architecture/architecture-sauvegarde-pitr-branching.md) | KubeStash, Stash, archivage binlog `MariaDBArchiver` et Courier `Branch` |
| [Observabilité Prometheus, Panopticon et Grafana](vue-architecture/architecture-supervision-observabilite.md) | Sidecar exporter, `kubedb-metrics`, Panopticon et Grafana Operator |

## Décisions d'architecture

| Décision | Arbitrage documenté |
| :--- | :--- |
| [ADR-001 : Topologie de clustering et épinglage LTS](decisions-architecture/adr-001-topologie-clustering-et-epinglage-lts.md) | Choix entre Autonome, Galera `12.3.2`, MaxScale `11.8.5` LTS et OCM |
| [ADR-002 : Stratégie de protection et de clonage](decisions-architecture/adr-002-kubestash-stash-pitr-branching.md) | Articulation entre KubeStash, Stash, reprise PITR et branches Courier |
| [ADR-003 : Métriques de stockage intégrées](decisions-architecture/adr-003-serveur-metriques-stockage-integre.md) | Passage à `storage-metrics-server` pour l'autoscaling des volumes |

## Analyses approfondies

| Analyse | Mécanismes détaillés |
| :--- | :--- |
| [Réconciliation Day-2 MariaDBOpsRequest](analyses-internes/reconciliation-day2-opsrequest.md) | Machine à états, 8 types d'opérations et contrôle `restart: auto` |
| [Autoscaling, recommandations, GitOps et migration](analyses-internes/boucles-autoscaling-gitops-migration.md) | Boucles VPA/stockage, Supervisor, contrôleur GitOps et `MariaDBMigration` |

## Sections associées

- [Accueil de la documentation](../index.md)
- [Tutoriels](../01-tutoriels/index.md)
- [Guides pratiques et runbooks](../02-guides-pratiques/index.md)
- [Référence technique](../03-reference/index.md)
