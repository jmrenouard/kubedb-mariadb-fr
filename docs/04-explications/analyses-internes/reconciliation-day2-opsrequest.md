# Fonctionnement interne de la réconciliation Day-2 MariaDBOpsRequest

La ressource `MariaDBOpsRequest` (`ops.kubedb.com/v1alpha1`) pilote toutes
les mutations Day-2 d'une base MariaDB de façon déclarative. L'opérateur
KubeDB Ops-Manager arbitre chaque transition sans laisser le Provisioner
interférer.

## Arbitrage entre Provisioner et Ops-Manager

En fonctionnement normal, le Provisioner maintient le `PetSet`, les
Services et les Secrets alignés sur la ressource `MariaDB`. Dès qu'un
objet `MariaDBOpsRequest` arrive, l'Ops-Manager prend le relais.

1. L'Ops-Manager vérifie la validité de la requête et passe sa phase à
   `Progressing` (ou `Denied` si une contrainte est violée).
2. Il place la ressource `MariaDB` en pause pour bloquer toute
   réconciliation concurrente du Provisioner.
3. Il applique la mutation ciblée sur les `PetSet`, PVC ou Secrets, puis
   met à jour la spécification `MariaDB` cible.
4. Il lève la pause afin que le Provisioner reprenne la supervision
   courante, et marque l'opération `Successful` ou `Failed`.

Une seule requête `MariaDBOpsRequest` s'exécute à la fois sur une même base
MariaDB. Exécuter deux opérations distinctes (mise à jour puis mise à
l'échelle) exige deux requêtes séquentielles.

## Machine à états et redémarrage conditionnel

En `v2026.11.15`, le champ `spec.configuration.restart` contrôle le
redémarrage des pods lors d'une opération `Reconfigure`. Le comportement
évite toute coupure inutile pour les paramètres dynamiques.

```mermaid
stateDiagram-v2
    [*] --> Pending : Creation MariaDBOpsRequest
    Pending --> Denied : Validation rejetee
    Pending --> Progressing : Pause de l'objet MariaDB

    state Progressing {
        [*] --> Mutation : Application sur PetSet ou Secrets
        Mutation --> EvalRestart : Type Reconfigure
        EvalRestart --> SansRedemarrage : restart = false (dynamique)
        EvalRestart --> EchecRestart : removeCustomConfig et restart = false
        EvalRestart --> RollingRestart : restart = true ou auto requis
        Mutation --> InPlaceResize : VerticalScaling InPlace faisable
        Mutation --> RollingRestart : Autres types ou repli Restart
        SansRedemarrage --> SyncCR : Mise a jour MariaDB CR
        InPlaceResize --> SyncCR : Mise a jour MariaDB CR
        RollingRestart --> SyncCR : Verification DBReady et sync CR
        SyncCR --> [*] : Reprise du Provisioner
    }

    Progressing --> Successful : Reprise terminee
    Progressing --> Failed : Erreur ou EchecRestart
    Successful --> [*]
    Failed --> [*]
    Denied --> [*]
```

![Machine à états et redémarrage conditionnel diagram 1](../../assets/diagrams/04-explications-analyses-internes-reconciliation-day2-opsrequest-d1.png)

Le contrôle `spec.configuration.restart` accepte trois valeurs exactes :

- **`auto` (par défaut) :** l'Ops-Manager analyse la configuration fournie
  et redémarre les pods uniquement lorsque MariaDB l'exige.
- **`"false"` :** aucun pod n'est redémarré. Les paramètres statiques ne
  sont pas rechargés, et `removeCustomConfig: true` échoue volontairement.
- **`"true"` :** l'Ops-Manager force un redémarrage glissant de tous les
  pods du `PetSet`.

## Mécanique des huit types d'opérations Day-2

| Type `spec.type` | Cible principale | Redémarrage des pods | Particularités techniques `v2026.11.15` |
| :--- | :--- | :--- | :--- |
| `HorizontalScaling` | `horizontalScaling.member` / MaxScale | Ajout ou retrait ordonné | Met à jour `PetSet` puis `spec.replicas` sur `MariaDB` |
| `VerticalScaling` | `verticalScaling.mariadb.resources` | `Restart` ou `InPlace` | `InPlace` via `pods/resize` (repli auto en distribué) |
| `VolumeExpansion` | `volumeExpansion.mariadb` / MaxScale | Selon `Online` ou `Offline` | Exige `ALLOWVOLUMEEXPANSION=true` sur la `StorageClass` |
| `UpdateVersion` | `updateVersion.targetVersion` | Glissant avec contrôles | Montée de version uniquement (aucun retour arrière) |
| `Reconfigure` | `configSecret`, `applyConfig`, `removeCustomConfig` | Contrôlé par `restart` | Fusionne `applyConfig` ou remplace le Secret monté |
| `ReconfigureTLS` | `tls.issuerRef`, `rotateCertificates`, `remove` | Glissant sur tous les pods | Ajoute, renouvelle, modifie ou supprime TLS |
| `RotateAuth` | Secret `<nom>-auth` ou utilisateur | Glissant sur tous les pods | Réutilisé par Courier lorsque `resetRootPassword: true` |
| `Restart` | Tous les pods du cluster | Glissant contrôlé | Maintient la disponibilité du cluster pendant le cycle |

### Mise à l'échelle horizontale et verticale

Pour `HorizontalScaling`, l'Ops-Manager ajuste le nombre de réplicas du
`PetSet` MariaDB (ou MaxScale) puis reporte le nouveau total dans `MariaDB`.

![Scaling horizontal](../../assets/architecture/horizontal-scaling.jpg)

Pour `VerticalScaling`, le champ `spec.verticalScaling.mariadb.resources`
définit les requêtes et limites CPU/mémoire (ainsi que `exporter` et
`coordinator`). Deux modes d'actuation existent via
`spec.verticalScaling.mode` :

- **`Restart` (par défaut) :** modifie le `PetSet` et redémarre chaque pod
  un par un selon les règles de tolérance aux pannes du cluster.
- **`InPlace` :** utilise la sous-ressource Kubernetes `pods/resize`
  (`InPlacePodVerticalScaling`, activée par défaut dès Kubernetes v1.33)
  sans redémarrage ni basculement. Si le nœud manque de capacité
  (`Infeasible`) ou si la base est distribuée, KubeDB bascule en `Restart`.

![Scaling vertical](../../assets/architecture/vertical-scaling.jpg)

### Extension de volume et montée de version

`VolumeExpansion` étend les PVC créés par le `VolumeClaimTemplate` du
`PetSet` en mode `Online` ou `Offline` selon le pilote CSI, puis actualise
`spec.storage` dans l'objet `MariaDB`.

![Extension de volume](../../assets/architecture/volume-expansion.jpeg)

`UpdateVersion` met à jour les images des `PetSet` vers une `MariaDBVersion`
supérieure (par exemple vers `12.3.2`). L'opérateur contrôle la
synchronisation après chaque nœud et refuse toute rétrogradation de version.

![Mise à jour MariaDB](../../assets/architecture/mdops-update.jpeg)

### Reconfiguration de paramètres et de TLS

Lors d'un `Reconfigure`, `configSecret` remplace entièrement le Secret
monté, tandis que `applyConfig` fusionne des fichiers `.cnf` dans le Secret
existant (ou en crée un nouveau). `removeCustomConfig: true` rétablit les
valeurs par défaut de MariaDB et impose un redémarrage (`auto` ou `"true"`).

![Reconfiguration MariaDB](../../assets/architecture/reconfigure.jpeg)

`ReconfigureTLS` orchestre l'ajout, la suppression, le changement d'émetteur
`cert-manager` ou la rotation (`rotateCertificates: true`), puis redémarre
les pods pour charger les nouveaux certificats.

![Reconfiguration TLS](../../assets/architecture/reconfigure-tls.jpeg)

## Observabilité des conditions de statut

La section `status.conditions` trace chaque étape interne : `Progressing`,
`ScaleUpCluster`, `ScaleDownCluster`, `VolumeExpansion`,
`PrepareCustomConfig`, `Reconfigure`, `RestartPetSetPods`, `DBReady`,
`Successful` et `Failed`. Chaque entrée porte un horodatage et une raison.

## Sections associées

| Thème | Document |
| :--- | :--- |
| Reconfiguration | [Reconfigurer les paramètres MariaDB](../../02-guides-pratiques/exploitation/reconfigurer-parametres-mariadb.md) |
| Mise à l'échelle horizontale | [Mettre à l'échelle horizontalement](../../02-guides-pratiques/exploitation/mettre-a-lechelle-horizontalement.md) |
| Mise à l'échelle verticale | [Mettre à l'échelle verticalement](../../02-guides-pratiques/exploitation/mettre-a-lechelle-verticalement.md) |
| Extension de volume | [Étendre les volumes de stockage](../../02-guides-pratiques/exploitation/etendre-volumes-stockage.md) |
| Montée de version | [Mettre à jour la version vers 12.3.2](../../02-guides-pratiques/exploitation/mettre-a-jour-version-mariadb.md) |
| Rotation TLS | [Ajouter, renouveler ou supprimer TLS](../../02-guides-pratiques/securite/reconfigurer-et-renouveler-tls.md) |
| Spécification CRD | [Référence OpsRequest, Autoscaler et Migration](../../03-reference/configuration/specification-opsrequest-et-autoscaler.md) |
