# RUSH. — RUNBOOK de la tâche quotidienne

Chaîne : **RUSH | Reportages & Immersions**. Slogan « Rien n'est coupé. ». Repost amélioré d'extraits de reportages **français** en immersion.
TikTok : compte @tamkoplay renommé RUSH (identifiant → @rushdocs ou @rush.docs après le 13/12). YouTube : « RUSH » @rushdocs.
Ne JAMAIS toucher aux autres comptes Zernio / canaux Buffer (TELLR, REPLIK, Partners in Vice, DrMetrix…).

## Comptes
- TikTok RUSH : Zernio, compte `6b14370d9ce8f574021d1435` (@tamkoplay, renommé RUSH).
- YouTube RUSH : Zernio, compte `6b1437210b7554c960f39a5d` (@rushdocs).
Publication via Zernio `call_tool posts_create_post` (scheduled_for + timezone Europe/Paris, account_id explicite).

## Règles éditoriales (décidées par Mathieu, font foi)
- **Reportages d'immersion** : contrôles routiers, gendarmerie/police sur la route, urgences/SAMU, pompiers, douane, métiers de nuit, galères du quotidien, situations absurdes. Le meilleur : un échange qui claque (réplique, excuse improbable, chiffre choc : vitesse, âge, amende).
- **Interdit** : violence, sang, scènes choquantes, mineurs identifiables en difficulté, politique, religion, immigration. En cas de doute → on écarte.
- **Sources horizontales uniquement** (magazines, docs : Enquête Choc, Enquête d'action, 90' Enquêtes, Zone interdite, Brigades d'élite…). Jamais de Shorts ni de vidéos déjà sous-titrées.
- Les 3 coups d'entrée = l'histoire en 3 temps courts tirés de l'extrait (ex. « IL ROULE » / « 157 KM/H » / « SANS PERMIS. »). Sous-titres fidèles (corriger la transcription, censurer les gros mots). Aucun jugement sur les personnes.
- Durée finale **61 à 90 s** (≈1,3 s d'entrée + extrait 57-85 s + 2,5 s de fin).

## Sources (le Mac de Mathieu télécharge, la tâche monte)
Même circuit que REPLIK : la tâche écrit `sources/todo.txt` (`id | lien | auto | auto`), Mathieu lance REPLIK-sources sur le Mac (boucle replik/outratl/tellr/rush), le Mac dépose la vidéo entière (≤ 25 min) + `<id>.info.json` dans la release `sources` de shinkoco/rush-videos. Lecture : `gh api repos/shinkoco/rush-videos/releases`, téléchargement `curl -L -H "Accept: application/octet-stream" -H "Authorization: token $(gh auth token)" <asset.url>`. Source épuisée → id dans `sources/done.txt` (le Mac supprime).

### Remplir todo.txt (mardi, jeudi, samedi)
Recherche sans téléchargement : `yt-dlp --flat-playlist --print "%(id)s | %(duration)s | %(view_count)s | %(channel)s | %(title)s" "https://www.youtube.com/results?search_query=<requête>&sp=EgIYAw%3D%3D"` (4-20 min).
Requêtes : « enquête choc contrôle routier », « gendarmes chauffards », « urgences nuit immersion », « douane immersion », « pompiers intervention reportage », « 90 minutes enquêtes », « brigades d'élite ». Vues élevées, titres en français. Samedi ~14, mardi/jeudi ~6 (test volume). Jamais un id déjà dans done.txt.

## Production (chaque jour, 4 vidéos — TEST VOLUME du 06/12 au 19/12/2026)
1. `pip install --break-system-packages faster-whisper opencv-python-headless yt-dlp` ; ffmpeg présent.
2. Transcription `python3 tools/transcribe.py <fichier> > mots.txt`, choix du **meilleur passage** (57-85 s, commence sur l'action, pas de temps mort), noté dans `published.json` (une source peut donner 2-3 extraits sans recouvrement).
3. `clips/AAAA-MM-JJ/<slug>.json` (format en tête de `tools/make_rush.py` : src, start, end, region si bandeaux/logos incrustés, intro ×3, source « Chaîne · Émission », captions avec *mot clé*, punch optionnel sur un chiffre fort), puis `nohup python3 tools/make_rush.py spec.json out.mp4` (3-6 min). NE PAS modifier la charte.
4. Contrôle : durée 61-90 s (ffprobe) + UNE planche de 6 images regardée (entrée lisible, sous-titres complets, pas de visage gênant coupé, rien de choquant).
5. Hébergement : branche orpheline `publish` (vidéos du jour et de la veille uniquement, push -f). URL `https://raw.githubusercontent.com/shinkoco/rush-videos/publish/AAAA-MM-JJ/<slug>.mp4`, attendre 200.

## Publication (TOUT EN AUTOMATIQUE, jamais de brouillon)
- TikTok : 4 posts à **11:40, 15:40, 19:40 et 22:10** (Europe/Paris ; si une vidéo est faible, ne pas la publier, 3 suffisent), réglages TikTok publics (draft false, PUBLIC_TO_EVERYONE, commentaires/duo/stitch ouverts, contentPreviewConfirmed et expressConsentGiven true). Jamais deux posts sur le même créneau.
- Légende : 1 phrase factuelle avec mot-clé au début (« Contrôle routier : … », « Urgences : … ») + « 🎥 <Émission> » + 5 hashtags : #rush + 2 de sujet + 2 parmi #reportage #immersion #documentaire #enquete. Jamais #fyp #pourtoi.
- YouTube (Zernio 6b1437210b7554c960f39a5d, youtube_settings type short) : **UNIQUEMENT des vidéos CREATIVE COMMONS DE CRÉATEURS** (décision de Mathieu du 06/12/2026, après un Short TMC bloqué dans le monde entier). Jusqu'à 2 Shorts par jour à 12:55 et 19:55, et ZÉRO si aucune vidéo CC vérifiée n'est disponible (ne jamais combler avec un reportage télé). Description : légende + « Source : <chaîne> — licence Creative Commons BY, <lien de la vidéo d'origine> » + « RUSH. Rien n'est coupé. »., titre ≤ 95 caractères (mot-clé au début), catégorie Divertissement (24), public, pas pour enfants. Description : légende + « RUSH. Rien n'est coupé. Abonne-toi. » + 3 hashtags.
- Mettre à jour `published.json`, commit + push sur main.

## Communication
Réponse finale = UNE ligne « RUSH : OK ». Si erreur : 2-3 phrases en français. Plus de sources → « RUSH : plus de sources, double-clique sur REPLIK-sources ».

## HUB (https://studiomgi.github.io) — à faire à chaque passage, après la publication
Écrire `hub/rush.json` dans CE dépôt (format complet : HUB.md de studiomgi/studiomgi.github.io, exemple : hub/tellr.json de TELLR) :
{"updated": "AAAA-MM-JJTHH:MM+01:00", "date_label": "Samedi 6 décembre", "alerts": [], "channel": {
  "name": "RUSH", "headline": [début, fin en gras], "summary": 1-2 phrases,
  "kpis": [cartes {platform, label, detail, value, unit "vues", bar} : TikTok et YouTube], "followers": {"label": "Abonnés TikTok", "value", "goal": 1000},
  "today": [{time, platform, title, status "programmé"|"publié"|"échec"}], "upcoming": [{day, text}],
  "trend": {labels 7 jours, series par plateforme}, "videos": [vidéos publiées avec vues], "notes": [phrases courtes], "analyses": [bilan chaque lundi : {date, title, tag, summary, points, decisions}] }}
Chiffres via Zernio (analytics_get_analytics / analytics_get_daily_metrics / accounts_get_follower_stats) ou Buffer (metrics), un seul appel par source. JAMAIS de chiffre inventé : null si inconnu.
SILENCE : `alerts` (préfixées « RUSH : ») = UNIQUEMENT erreurs et gros blocages non résolus (publication refusée, compte déconnecté, plus de sources). Tout le reste dans `notes`. Relire le fichier avant d'écrire, ne remplacer que les clés mises à jour. Commit + push avec le reste.


## TEST VOLUME (décision de Mathieu du 05/12/2026)
Du 06/12 au 19/12 : 4 TikTok par jour (YouTube : 2 Shorts). La qualité prime : jamais un moment moyen pour remplir un créneau. Le samedi 19/12, ajouter une entrée dans `analyses` du hub : vues moyennes par vidéo, abonnés gagnés, décision garder / baisser / monter.

## DROITS : sources bloquées (décision du 06/12/2026)
Le 06/12, un Short issu de « 90' Enquêtes » (TMC) a été revendiqué par Content ID et BLOQUÉ EN FRANCE sur YouTube.
- Ne plus utiliser de sources du GROUPE TF1 (TF1, TMC, TFX, LCI : « 90' Enquêtes », « Appels d'urgence », « Sept à huit »…), ni sur TikTok ni sur YouTube. Les écarter dans todo.txt et mettre les sources déjà téléchargées dans done.txt.
- Privilégier les chaînes YouTube de producteurs indépendants ou de documentaires mis en ligne gratuitement (Brut, Konbini, documentaires de chaînes YouTube natives…). ATTENTION : la chaîne YouTube « Enquête Choc » remet en ligne des émissions TMC (90' Enquêtes) : la source du Short bloqué venait de là. Vérifier l'émission d'origine (titre, description, logo), pas seulement la chaîne YouTube, et noter la chaîne d'origine de chaque vidéo dans published.json.
- Si une autre émission est revendiquée (l'info apparaît dans YouTube Studio ; Mathieu la signale), ajouter son nom à cette liste.

## SOURCES CREATIVE COMMONS (décision du 06/12/2026)
Deux familles de sources :
1. **Reportages** (hors groupe TF1) → TikTok uniquement.
2. **Immersions de créateurs en Creative Commons** → TikTok ET YouTube. Ex. : Voyage sans limite (immersions à l'étranger), TPZ (enquêtes de créateur), Vie Réelle (la vie dans un pays).
Recherche : même commande yt-dlp mais avec le filtre CC `&sp=EgIwAQ%3D%3D`.
VÉRIFICATION OBLIGATOIRE avant d'utiliser une source CC sur YouTube : (a) `license` du `<id>.info.json` contient « Creative Commons » ; (b) la chaîne est l'AUTEUR (créateur face caméra ou voix off du créateur, pas de logo de chaîne télé, pas une chaîne de compilation type « Documentaires HD France ») ; (c) pas de musique commerciale ni d'extraits télé à l'intérieur du passage choisi. Un doute = TikTok uniquement.
Préfixer les ids CC par `cc-` dans todo.txt. Pour les vidéos de plus de 25 min, demander un extrait de 20 min (début | fin en secondes) autour du passage le plus fort (chapitres, titre).
Mêmes interdits que le reste (pas de violence, de sexe, de politique, de religion comme sujet). Créditer la chaîne d'origine dans chaque légende TikTok (« 🎥 <Chaîne> sur YouTube »).
