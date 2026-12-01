# Architecture opérateur de Courier (branchement, migration) et Supervisor

Au-delà du provisionnement, KubeDB `v2026.11.15` intègre deux opérateurs
transverses optionnels. **KubeDB Courier** (`v0.9.0`) gère la mobilité des
données et **KubeDB Supervisor** (`v2026.2.16`) gouverne la maintenance.

Cette vue détaille le branchement Copy-on-Write mono-cluster et
multi-cluster, puis le compare aux sauvegardes et à la migration CDC. Elle
décrit ensuite la boucle fermée des recommandations préventives.

## Architecture de branchement CSI avec KubeDB Courier

Une branche (`Branch`, groupe `courier.kubedb.com/v1alpha1`) produit une
base KubeDB indépendante et accessible en écriture à partir d'instantanés
CSI Copy-on-Write (CoW) sur Ceph RBD ou stockage CSI équivalent.

Les clones CoW partagent initialement les blocs de l'instantané source et
allouent de nouveaux blocs uniquement lors des écritures divergentes. Les
modifications sur la branche n'altèrent jamais la source.

### Mode mono-cluster (`Local`)

En mode mono-cluster (`spec.target.clusterName` vide), `kubedb-courier`
pilote la source et la cible dans un seul cluster. Les deux bases partagent
le même espace de noms ou utilisent deux espaces distincts.

![Branchement mono-cluster](../../assets/architecture/branch-overview.svg)

Lorsqu'une source possède plusieurs PVC, Courier utilise un
`VolumeGroupSnapshot` si une `VolumeGroupSnapshotClass` compatible existe.
À défaut, il capture des `VolumeSnapshot` individuels, qui n'offrent pas
d'atomicité globale entre volumes.

Pour un branchement inter-espaces de noms, un PVC ne peut référencer qu'un
instantané de son propre espace. Courier importe donc chaque handle dans
l'espace cible via un couple `VolumeSnapshotContent` et `VolumeSnapshot`,
puis clone les PVC avant que le Provisioner adopte la cible.

### Mode multi-cluster OCM (`Initiator` et `Creator`)

Le branchement inter-clusters s'appuie sur **Open Cluster Management
(OCM)** avec `kubedb-courier-addon-manager` (`v0.8.0`) sur le hub et un
`courier-agent` déployé sur les clusters gérés `source` et `target`.

![Branchement OCM](../../assets/architecture/branch-cross-cluster.svg)

Le hub OCM véhicule uniquement les définitions Kubernetes, les Secrets
requis et les références d'instantanés, jamais les données de la base. Les
deux clusters doivent impérativement joindre **le même backend Ceph RBD**
sur le réseau avec des paramètres CSI compatibles.

Deux installations Ceph indépendantes portant le même nom de `StorageClass`
ne peuvent pas partager de handles d'instantanés. Chaque contrôleur reflète
son rôle dans `status.mode` :

| Mode `status.mode` | Localisation | Responsabilité dans le flux |
| :--- | :--- | :--- |
| `Local` | Cluster unique | Capture, importe les instantanés, clone les PVC et pilote la cible |
| `Initiator` | Cluster `source` | Prend les instantanés, crée le `BranchWork` sur le hub et reflète le statut |
| `Creator` | Cluster `target` | Reçoit le `ManifestWork` OCM, importe les handles et finalise la cible |

Le manager du hub traduit chaque `BranchWork` en `ManifestWork` pour le
cluster cible, puis remonte la progression vers la `Branch` source via le
retour de statut `ManifestWork`.

## Branchement, sauvegarde et migration CDC

Trois mécanismes KubeDB copient des données, mais chacun répond à une
contrainte métier distincte et ne remplace pas les deux autres.

| Capacité | Question métier | Mécanisme technique | Indépendance du stockage |
| :--- | :--- | :--- | :--- |
| **Branchement (`Branch`)** | Obtenir une copie de travail isolée pour dev, CI ou agents IA | Cliché CSI Copy-on-Write sur Ceph RBD (`Local` ou OCM) | Partage le backend de stockage source (non destiné au DR) |
| **Sauvegarde (KubeStash / Stash)** | Restaurer la base après perte du cluster ou du stockage | Export chiffré `restic` vers S3, GCS, Azure, MinIO ou NFS | Copie durable indépendante hors backend primaire |
| **Migration (`MySQLMigration`, `MariaDBMigration`)** | Migrer une base externe (RDS ou sur site) vers KubeDB | Job Courier : schéma, cliché parallèle puis flux CDC | Source intacte, arrêt des écritures limité au drainage du lag |

La migration Courier maintient la base source en service pendant la copie
du schéma et le cliché parallèle. L'interruption se réduit au court délai
nécessaire pour drainer le lag CDC à zéro et basculer les clients.

## Héritage, rafraîchissement et gestion des échecs d'une branche

Courier dérive la base cible depuis la source (version, configuration et
Secrets copiés, TLS) tout en appliquant les surcharges de `spec.target`
(`storageClassName`, `resources`, `issuerRef`). Il annote la cible avec
`kubedb.com/branched-from` (`{"cluster":"...","source":"ns/nom"}`).

Tant que la branche gère la cible, cette base porte
`deletionPolicy: Delete`. La politique `spec.deletionPolicy` de la `Branch`
fixe le devenir final : `Delete` supprime cible, PVC et clichés, tandis que
`Orphan` détache une base autonome.

L'ordre d'exécution protège les consommateurs contre toute fuite de données
ou d'accès :

1. **Isolation d'accès (`resetRootPassword: true`) :** Courier applique une
   rotation d'identifiant sur la cible (via `OpsRequest` si le moteur
   l'exige) avant toute post-action. Sans cette option, le mot de passe
   source est copié dans un Secret distinct.
2. **Préparation (`spec.postActions[]`) :** Courier exécute des Jobs
   séquentiels dans l'espace cible pendant `ActionsRunning` pour masquer
   les données sensibles ou injecter des jeux de test.
3. **Signal de disponibilité :** les clients attendent
   `status.phase: Ready` sur la `Branch`, et non sur le Service de la base
   qui existe avant la fin des post-actions.

Un rafraîchissement planifié (`spec.schedule.cron`, avec préfixe optionnel
`CRON_TZ=...`) capture d'abord un cliché neuf, met la cible en pause et
remplace ses PVC. Il relance ensuite la rotation et les post-actions,
incrémente `status.refreshGeneration` et écarte les écritures locales.

Les limites `spec.historyLimit` (`success: 3`, `failed: 2` par défaut)
bornent uniquement les journaux d'exécution dans `status.history` et ne
conservent pas d'anciens clichés de retour arrière. La colonne `FRESHNESS`
mesure le temps écoulé depuis `lastSuccessfulRefreshTime`.

En cas d'erreur, la `Branch` passe en `Failed` avec trois comportements
distincts selon la cause :

- **Échec terminal d'une post-action :** Courier suspend le Job en gardant
  le pod et ses journaux, puis attend une correction du manifeste `Branch`.
- **Branche ponctuelle sans planification :** l'objet reste en `Failed`
  jusqu'à modification de sa spécification.
- **Branche planifiée face à une erreur transitoire :** Courier relance
  automatiquement après environ une minute. Un échec de capture du nouveau
  cliché laisse la base cible précédente active sans perte.

## Gouvernance préventive : Ops-Manager et KubeDB Supervisor

Les correctifs de sécurité, expirations TLS et rotations de secrets créent
un risque opérationnel majeur lorsqu'ils reposent sur des rappels manuels.
KubeDB automatise cette hygiène via le tandem **Ops-Manager** (`v0.56.0`)
et **Supervisor** (`v2026.2.16`).

![Recommandations](../../assets/architecture/recommendation-generation.png)

L'Ops-Manager inspecte les bases `Ready` selon
`--recommendation-resync-period` (`1h0m0s` par défaut). Il crée des objets
`Recommendation` (`supervisor.appscode.com/v1alpha1`) pour les mises à jour
de version, les rotations TLS et les rotations d'authentification.

```mermaid
flowchart LR
    DB["Base MySQL ou MariaDB (Ready)"]
    OM["Ops-Manager (evaluation periodique)"]
    REC["Recommendation (Pending)"]
    POL["ApprovalPolicy (targets et operations)"]
    WIN["MaintenanceWindow / ClusterMaintenanceWindow"]
    SUP["KubeDB Supervisor (v2026.2.16)"]
    OPS["MySQLOpsRequest / MariaDBOpsRequest"]
    STAT["Statut Recommendation (Succeeded / Failed / Skipped)"]

    DB -->|"Inspection"| OM
    OM -->|"Genere"| REC
    POL -->|"Auto-approbation"| SUP
    WIN -->|"Fenetre autorisee"| SUP
    REC --> SUP
    SUP -->|"Cree operation"| OPS
    OPS -->|"Evalue regles CEL"| STAT
```

![Gouvernance préventive : Ops-Manager et KubeDB Supervisor diagram 1](../../assets/diagrams/04-explications-vue-architecture-architecture-courier-et-recommandations-operateur-d1.png)

Le Supervisor découple trois responsabilités à travers ses quatre CRD :

- **`Recommendation` :** définit le **quoi** (`spec.target`,
  `spec.operation`, `spec.backoffLimit`, `spec.deadline`,
  `spec.requireExplicitApproval`) et suit les phases `Pending`, `Waiting`,
  `InProgress`, `Succeeded`, `Failed` et `Skipped`.
- **`ApprovalPolicy` :** définit le **qui est approuvé** via ses champs
  racine `targets` (groupe, genre et opérations optionnelles) et
  `maintenanceWindowRef`. Le champ `spec.requireExplicitApproval: true` sur
  une recommandation ignore toute politique automatique.
- **`MaintenanceWindow` et `ClusterMaintenanceWindow` :** définissent le
  **quand** par jours récurrents (`spec.days`) ou dates fixes UTC
  (`spec.dates`) combinés en OU logique.

Le Supervisor résout la fenêtre selon un ordre strict : fenêtre explicite
(`status.approvedWindow`), sinon `MaintenanceWindow` par défaut de l'espace
(`spec.isDefault: true`), sinon `ClusterMaintenanceWindow` par défaut. Sans
fenêtre trouvée, l'objet reste `Pending`.

Pour interpréter un `OpsRequest`, le Supervisor évalue trois expressions
CEL (`spec.rules` : `success`, `inProgress`, `failed`) sur son bloc
`status`. Il passe en `Skipped` les objets remplacés (`outdated: true`) et
borne la concurrence par `status.parallelism`.

### Règle proportionnelle des deux tiers et échéances

Pour `RotateTLS` et `RotateAuth`, l'Ops-Manager additionne trois délais
avant expiration (`year`, `month`, `day`, soit **1 mois** par défaut). Si
la durée de vie totale d'un certificat ou de `spec.authSecret.rotateAfter`
est inférieure à ce délai, la règle statique ne se déclencherait jamais.

KubeDB applique alors un **repli proportionnel aux deux tiers** : l'alerte
est émise après **2/3** de la durée de vie (environ 1/3 restant). Un Secret
avec `rotateAfter: 1h` crée ainsi une recommandation après 40 minutes.

Pour les mises à jour de même version, l'Ops-Manager utilise
`--enable-deadline` (`false`) et `--max-evaluation-period-before-deadline`
(`168h0m0s`). À l'échéance `spec.deadline`, sans approbation explicite
requise, le Supervisor exécute l'opération.

## Sections associées

| Thème | Document |
| :--- | :--- |
| Protection et branchement | [Architecture de sauvegarde, reprise PITR et branchement](architecture-sauvegarde-pitr-branching.md) |
| Boucles d'automatisation | [Autoscaling, recommandations, GitOps et migration](../analyses-internes/boucles-autoscaling-gitops-migration.md) |
| Installation Courier | [Installer et configurer KubeDB Courier](../../02-guides-pratiques/deploiement/configurer-courier-branching-et-migration.md) |
| Activation Supervisor | [Activer Supervisor et configurer les recommandations](../../02-guides-pratiques/deploiement/configurer-supervisor-et-recommandations.md) |
| Spécifications Supervisor | [Spécifications Recommendation, MaintenanceWindow et ApprovalPolicy](../../03-reference/configuration/specification-supervisor-et-recommandations.md) |
| Spécification Branch | [Spécification de la CRD Branch](../../03-reference/configuration/specification-crd-branch.md) |
