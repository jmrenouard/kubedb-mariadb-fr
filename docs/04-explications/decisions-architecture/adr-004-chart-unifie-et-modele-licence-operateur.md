# ADR-004 : chart unifié, filtrage par Feature Gates et modèle de licence

| Attribut | Valeur |
| :--- | :--- |
| **Statut** | Accepté |
| **Date** | `2026-11-15` |
| **Décideurs** | Ingénierie Plateforme, Ingénierie Base de Données, Sécurité |
| **Version cible** | Opérateur KubeDB `v2026.11.15` (MySQL `v0.62.0` et MariaDB `v0.53.0`) |

## Contexte

Jusqu'à `v2021.01.26` (`v0.16.x`), KubeDB distribuait des charts distincts
pour l'édition communautaire, l'édition entreprise et les catalogues. La
version `v2026.11.15` (`kubeVersion >= 1.26.0-0`) regroupe les 16
sous-charts dans un unique chart OCI : `oci://ghcr.io/appscode-charts/kubedb`.

Ce chart active sept moteurs par défaut (`Elasticsearch`, `Kafka`,
`MariaDB`, `MongoDB`, `MySQL`, `Postgres`, `Redis`). Il propose cinq canaux
(Helm 3, YAML, ArgoCD, FluxCD, OpenShift) et trois modes de licence.

Sans cadre standardisé, les clusters accumulent des catalogues inutilisés
et subissent des dérives GitOps sur les webhooks TLS. Les montées de
version exposent aussi à des erreurs de schéma CRD.

## Arbre de décision déploiement et licence

```mermaid
flowchart TD
    Start["Deploiement operateur KubeDB v2026.11.15"]
    Net{"Cluster connecte ou air-gapped ?"}
    Air["Miroir registre (registryFQDN + proxies.*) + featureGates MySQL/MariaDB"]
    Chan{"Canal de deploiement plateforme ?"}

    Helm["Helm 3 ou YAML (skipCleaner=true) dans namespace kubedb"]
    Argo["ArgoCD : 3 Applications ordonnees + ignoreDifferences webhooks"]
    Flux["FluxCD : OCI HelmRepository + HelmRelease v2 (crds: CreateReplace)"]
    OCP["OpenShift : distro.ubi=operator, kubedb-certified ou OperatorHub"]

    Lic{"Distribution de la licence ?"}
    LicFile["Secret global.license (rotation a chaud sans reinstallation)"]
    LicOff["offline-license-server integre au pipeline CI/CD"]
    LicProx["license-proxyserver v2026.2.16 (namespace kubeops)"]

    Start --> Net
    Net -->|"Air-gapped"| Air
    Net -->|"Connecte"| Chan
    Air --> Chan

    Chan -->|"Standard ou CLI"| Helm
    Chan -->|"GitOps ArgoCD"| Argo
    Chan -->|"GitOps FluxCD"| Flux
    Chan -->|"Red Hat OpenShift"| OCP

    Helm --> Lic
    Argo --> Lic
    Flux --> Lic
    OCP --> Lic

    Lic -->|"Cluster isole"| LicFile
    Lic -->|"Pipeline CI/CD ou air-gapped"| LicOff
    Lic -->|"Multi-operateurs AppsCode"| LicProx
```

![Arbre de décision déploiement et licence diagram 1](../../assets/diagrams/04-explications-decisions-architecture-adr-004-chart-unifie-et-modele-licence-operateur-d1.png)

## Options envisagées et compromis

### Canal de déploiement de l'opérateur

| Canal | Mécanisme principal | Gestion des CRD et webhooks | Complexité | Verdict |
| :--- | :--- | :--- | :---: | :--- |
| **Helm 3 direct** | `helm upgrade -i` sur `oci://ghcr.io/appscode-charts/kubedb` | Pré-application manuelle des CRD avant `helm upgrade` | Faible | **Retenue** (standard et air-gapped) |
| **YAML rendu** | `helm template --set global.skipCleaner=true` puis `kubectl apply` | Aucune dépendance Helm en production, rotation ciblée via `--show-only` | Moyenne | **Retenue** (clusters sans Helm) |
| **ArgoCD** | 3 `Application` : `ace-user-roles`, `license-proxyserver`, `kubedb` | Exige `ace-user-roles.enabled: false` et `ignoreDifferences` (`caBundle`, `reload`) | Élevée | **Retenue** (GitOps ArgoCD) |
| **FluxCD** | `HelmRepository` OCI + `HelmRelease` `helm.toolkit.fluxcd.io/v2` | Mise à jour automatique des CRD via `crds: CreateReplace` | Moyenne | **Retenue** (GitOps FluxCD) |
| **OpenShift** | Option A (`distro.openshift`/`ubi=operator`), Option B (`kubedb-certified-crds` + `kubedb-certified`), Option C (OperatorHub `Kubedb` CR) | Intégration native SCC et certification Red Hat | Moyenne | **Retenue** (clusters OpenShift) |

### Modèle de distribution de la licence

| Modèle de licence | Mécanisme | Rotation et renouvellement | Cas d'usage cible | Verdict |
| :--- | :--- | :--- | :--- | :--- |
| **Fichier statique (`global.license`)** | Secret `<release>-license` injecté via `--set-file` ou `valuesFrom` | Rotation à chaud sans coupure via `--reuse-values` ou `--show-only` | Clusters autonomes, bacs à sable, air-gapped | **Retenue** (défaut simple) |
| **Pipeline `offline-license-server`** | Obtention automatisée du fichier licence depuis le pipeline CI/CD | Intégrée aux cycles de livraison sans intervention manuelle | Usines CI/CD et réseaux air-gapped automatisés | **Retenue** (CI/CD déconnecté) |
| **`license-proxyserver` (`v2026.2.16`)** | Service centralisé dans `kubeops` servant KubeDB et opérateurs AppsCode | Suppression du drapeau `global.license` sur chaque chart client | Parcs multi-opérateurs (KubeDB, KubeStash, KubeVault) et ArgoCD | **Retenue** (plateforme mutualisée) |

### Isolation réseau (`global.networkPolicy`)

| Variante | Ressource générée | Condition d'adoption | Verdict |
| :--- | :--- | :--- | :--- |
| **`flavor: kubernetes` (défaut)** | `networking.k8s.io/v1` `NetworkPolicy` | Tout cluster exécutant un CNI compatible (Calico, Antrea, Cilium) | **Retenue** (standard portable) |
| **`flavor: cilium`** | `CiliumNetworkPolicy` | Clusters standardisés sur le CNI Cilium avec filtrage eBPF | **Retenue** (clusters Cilium) |
| **Politiques désactivées** | Aucune politique générée par KubeDB | Politiques gérées manuellement hors chart en préservant les 5 flux requis | **Déconseillée** (risque d'oubli) |

## Décision

1. **Adopter le chart OCI unifié dans l'espace `kubedb` :** déployer
   `oci://ghcr.io/appscode-charts/kubedb` `v2026.11.15` dans le namespace
   `kubedb` (standard depuis `v2021.08.23`). Désactiver les cinq moteurs
   par défaut hors périmètre pour ne garder actifs que
   `global.featureGates.MySQL: true` et `global.featureGates.MariaDB: true`.
2. **Standardiser la distribution des licences selon la topologie :**
   utiliser `license-proxyserver` (`v2026.2.16` dans `kubeops`) sur les
   plateformes GitOps ArgoCD ou multi-opérateurs AppsCode. Utiliser le
   Secret `global.license` (ou `offline-license-server`) sur les clusters
   isolés et air-gapped, avec renouvellement à chaud.
3. **Encadrer GitOps et OpenShift par des profils stricts :** sous ArgoCD,
   déployer les trois `Application` dans l'ordre avec `ignoreDifferences`
   sur les Secrets TLS, `caBundle` et `reload`. Activer
   `crds: CreateReplace` sous FluxCD et choisir l'option adaptée sur
   OpenShift.
4. **Activer `global.networkPolicy.enabled: true` en production :** choisir
   `flavor: cilium` sur les clusters Cilium et `flavor: kubernetes` partout
   ailleurs pour limiter le trafic aux cinq flux internes requis.
5. **Appliquer une gouvernance explicite des CRD :** Helm ne met pas à jour
   les CRD existantes lors d'un `helm upgrade`. Pré-appliquer
   `kubedb-catalog-crds.yaml`, `petset`, `placementpolicies`
   (`--server-side --force-conflicts`), Courier et Supervisor avant upgrade.

## Conséquences

### Positives

- **Surface opérationnelle minimale :** limiter `featureGates` à MySQL et
  MariaDB réduit la mémoire de l'opérateur et allège les catalogues. Le
  miroir air-gapped se restreint aux scripts `operator`, `mysql` et
  `mariadb`.
- **Zéro dérive GitOps :** `ignoreDifferences` supprime les faux statuts
  `OutOfSync` liés aux certificats de webhooks sous ArgoCD. Sous FluxCD,
  `crds: CreateReplace` évite les schémas CRD obsolètes.
- **Renouvellement de licence sans coupure :** la mise à jour du Secret
  `<release>-license` (ou via `license-proxyserver`) se propage à chaud.
  Les bases MySQL et MariaDB ne redémarrent pas.

### Négatives et risques d'exploitation

- **Discipline de mise à jour CRD hors FluxCD :** ignorer la pré-application
  des CRD avant un `helm upgrade` provoque des erreurs `unknown field` sur
  les nouvelles ressources `Recommendation`, `Branch` ou catalogues.
- **Rupture depuis les anciennes versions `v0.16.x` :** les clusters
  antérieurs ou égaux à `v2021.01.26` exigent une désinstallation complète
  de l'ancien opérateur suivie d'une réinstallation sur le chart unifié.
- **Dépendances Docker Hub en air-gapped :** certaines images auxiliaires
  viennent de Docker Hub (`docker.io/tianon/toybox`,
  `docker.io/mariadb/maxscale`). Les deux catalogues exigent alors
  `proxies.dockerHub` (et `global.insecureRegistries` si autosigné).

## Sections associées

| Thème | Document |
| :--- | :--- |
| Architecture globale | [Architecture globale de l'opérateur KubeDB](../vue-architecture/architecture-operateur-kubedb-mysql-mariadb.md) |
| Installation Helm / YAML | [Installer l'opérateur KubeDB avec Helm 3 ou YAML](../../02-guides-pratiques/deploiement/installer-operateur-kubedb-helm.md) |
| Installation air-gapped | [Installer l'opérateur KubeDB en environnement déconnecté](../../02-guides-pratiques/deploiement/installer-operateur-kubedb-air-gapped.md) |
| Déploiement GitOps / OpenShift | [Déployer l'opérateur KubeDB avec ArgoCD, FluxCD ou OpenShift](../../02-guides-pratiques/deploiement/installer-operateur-kubedb-gitops-openshift.md) |
| Mise à jour et licence | [Mettre à jour l'opérateur et renouveler la licence sans coupure](../../02-guides-pratiques/exploitation/mettre-a-jour-et-renouveler-licence-operateur.md) |
| Référence valeurs Helm | [Valeurs Helm, Feature Gates et paramètres air-gapped](../../03-reference/configuration/valeurs-helm-et-feature-gates-operateur.md) |
