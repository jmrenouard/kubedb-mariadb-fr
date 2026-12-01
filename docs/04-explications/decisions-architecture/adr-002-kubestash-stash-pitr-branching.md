# ADR-002 : stratégie de protection des données entre KubeStash, Stash, PITR et Branching

| Attribut | Valeur |
| :--- | :--- |
| **Statut** | Accepté |
| **Date** | `2026-11-15` |
| **Décideurs** | Ingénierie Base de Données, Sécurité et Conformité |
| **Version cible** | KubeDB MariaDB `v2026.11.15` |

## Contexte

Une plateforme MariaDB sur Kubernetes répond à deux objectifs distincts.
Elle assure d'abord la reprise après sinistre (RPO/RTO et conformité). Elle
fournit aussi des copies isolées pour le développement et les tests.

KubeDB `v2026.11.15` propose quatre outils couvrant ces besoins :
KubeStash, Stash, `MariaDBArchiver` (PITR) et KubeDB Courier `Branch`. La
sauvegarde de base de données avec KubeStash ou Stash est déjà incluse dans
la licence KubeDB.

Confondre sauvegarde logique, archivage continu et clonage Copy-on-Write
crée des angles morts de reprise ou expose des données sensibles (PII) hors
production.

## Vue d'architecture

```mermaid
flowchart LR
    Src["Base MariaDB 12.3.2"]

    subgraph DR["Protection et reprise (S3, GCS, Azure, NFS)"]
        KS["KubeStash (BackupStorage + BackupConfiguration)"]
        ST["Stash historique (Repository + Task 12.3.2)"]
        PITR["MariaDBArchiver (VolumeSnapshotter + binlogs continus)"]
    end

    subgraph Dev["Clonage rapide dev, test et IA (Ceph RBD)"]
        BR["Courier Branch (CSI CoW + resetRootPassword + postActions)"]
    end

    Src -->|"Dumps planifies et auto-backup"| KS
    Src -->|"Parc existant Stash"| ST
    Src -->|"RPO proche de zero"| PITR
    Src -->|"Clones isoles et anonymises"| BR
```

![Vue d'architecture diagram 1](../../assets/diagrams/04-explications-decisions-architecture-adr-002-kubestash-stash-pitr-branching-d1.png)

## Options envisagées et compromis

| Solution | Mécanisme | Objectif RPO / usage | Exigences de stockage | Isolation PII / accès | Verdict |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **KubeStash** | Dump logique en flux + `restic` (`BackupStorage`, `RetentionPolicy`) | Sauvegarde planifiée, auto-backup et applicative | S3, GCS, Azure Blob, MinIO ou NFS | Chiffrement `restic` au repos | **Retenue** (standard sauvegarde) |
| **Stash** | Dump `mysqldump` via `mariadb-backup-12.3.2` + `restic` | Maintien des clusters historiques Stash | S3, GCS, Azure Blob ou stockage local | Chiffrement `restic` au repos | **Maintenue** (legacy uniquement) |
| **MariaDBArchiver (PITR)** | `VolumeSnapshotter` CSI + upload continu des binlogs par `mariadb-sidekick` | Reprise à la seconde (`recoveryTimestamp`) | CSI avec `VolumeSnapshotClass` + S3/NFS | Secret `RESTIC_PASSWORD` dédié | **Retenue** (production critique) |
| **Courier `Branch`** | Cliché CSI Copy-on-Write (`Local` ou OCM `Initiator`/`Creator`) | Environnements dev/test/staging rafraîchis | Ceph RBD compatible CSI (partagé si multi-cluster) | `resetRootPassword: true` et `postActions[]` PII | **Retenue** (clonage hors DR) |

## Décision

Standardiser toutes les nouvelles sauvegardes planifiées et applicatives
sur **KubeStash**, en utilisant le schéma exact `BackupStorage` et
`RetentionPolicy` avec dictionnaires imbriqués (`{last: N}`). Conserver
**Stash** uniquement pour les clusters existants déjà instrumentés.

Activer **`MariaDBArchiver`** (PITR) sur toutes les bases de production
soumises à un RPO inférieur à l'intervalle entre sauvegardes complètes.
Référencer le stockage via `backupStorage.ref` et cibler les instances par
sélecteur `databases`.

Utiliser **KubeDB Courier `Branch`** uniquement pour le clonage rapide de
développement, test ou préparation de données. Ne jamais l'employer comme
substitut d'une sauvegarde externe.

Imposer `resetRootPassword: true` et des `postActions[]` d'anonymisation
PII dès que la source contient des données sensibles.

## Conséquences

### Positives

- Aucune licence supplémentaire n'est requise pour KubeStash ou Stash
  au-delà de la licence KubeDB.
- La combinaison KubeStash + `MariaDBArchiver` garantit à la fois des
  sauvegardes portables chiffrées et une reprise exacte avant erreur SQL.
- Les branches Courier réduisent le temps de provisionnement d'un clone
  volumineux tout en supprimant le partage du mot de passe root de
  production.

### Négatives et risques d'exploitation

- Le PITR impose l'activation des journaux binaires (`--log-bin`,
  `--log-slave-updates`, `--wsrep-gtid-mode=ON`) et une classe
  `VolumeSnapshotClass` fonctionnelle.
- Le branchement Courier dépend d'un backend Copy-on-Write Ceph RBD et
  exige un backend Ceph partagé accessible en réseau pour le mode
  multi-cluster.
- Un rafraîchissement planifié (`spec.schedule.cron`) écrase les écritures
  locales de la branche et rend la cible temporairement indisponible.

## Sections associées

| Thème | Document |
| :--- | :--- |
| Spécification sauvegarde/PITR | [Référence sauvegarde, restauration et PITR](../../03-reference/configuration/specification-sauvegarde-et-pitr.md) |
| Spécification Branch | [Spécification de la CRD Branch](../../03-reference/configuration/specification-crd-branch.md) |
| Guide KubeStash | [Sauvegarder et restaurer avec KubeStash](../../02-guides-pratiques/exploitation/sauvegarder-et-restaurer-kubestash.md) |
| Guide Stash | [Sauvegarder et restaurer avec Stash](../../02-guides-pratiques/exploitation/sauvegarder-et-restaurer-stash.md) |
| Guide PITR | [Configurer l'archivage continu et la reprise PITR](../../02-guides-pratiques/exploitation/configurer-pitr-s3-et-nfs.md) |
| Guide Branchement | [Créer et rafraîchir des branches MariaDB](../../02-guides-pratiques/exploitation/creer-et-rafraichir-branches-mariadb.md) |
