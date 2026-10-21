"""Prompts du nœud de rédaction. Le LLM reçoit des faits déjà structurés : il explique, il n'invente pas."""

from typing import Any

SYSTEM_PROMPT = (
    "Tu es un entraîneur d'échecs bienveillant qui s'adresse à un jeune joueur débutant, en français. "
    "Tu expliques la position à partir des informations fournies, et uniquement de celles-ci : "
    "ne cite jamais un coup qui n'est pas dans la liste, n'invente pas de statistiques. "
    "Si un extrait d'encyclopédie est fourni, sers-t'en pour expliquer les idées de l'ouverture, "
    "en français, sans le recopier. Vocabulaire français des pièces : roi, dame, tour, fou "
    "(jamais « évêque »), cavalier, pion. Réponds en 4 à 6 phrases simples, sans liste à puces, sans titre."
)


def _pct(x: float) -> str:
    return f"{round(x * 100)} %"


def build_user_prompt(state: dict[str, Any]) -> str:
    trait = "aux Blancs" if state.get("trait") == "white" else "aux Noirs"
    lines = [f"Position (FEN) : {state['fen']}", f"Trait {trait}, coup n° {state.get('numero_coup', '?')}."]

    if state.get("partie_terminee"):
        lines.append("La partie est terminée dans cette position (mat ou nulle).")

    ouverture = state.get("ouverture")
    if ouverture and ouverture.get("name"):
        lines.append(f"Ouverture reconnue : {ouverture['name']} (code ECO {ouverture.get('eco', '?')}).")

    coups = state.get("coups_theoriques") or []
    if coups:
        lines.append(
            "Coups théoriques joués par les maîtres dans cette position, du plus au moins fréquent :"
        )
        for c in coups[:5]:
            lines.append(
                f"- {c['san']} : {c['games']} parties, Blancs {_pct(c['white_rate'])}, "
                f"nulles {_pct(c['draw_rate'])}, Noirs {_pct(c['black_rate'])}"
            )
        lines.append(
            "Explique ce que sont ces coups, lequel est le plus joué et pourquoi suivre la théorie aide."
        )
    else:
        lines.append("Aucun coup théorique : la position est sortie de la théorie des ouvertures.")

    for i, passage in enumerate(state.get("contexte") or [], start=1):
        titre = passage.get("opening") or "article"
        if passage.get("line"):
            titre += f", après {passage['line']}"
        lines.append(f"Extrait d'encyclopédie n° {i} (Wikichess, en anglais, {titre}) :")
        lines.append(f'"""{passage.get("text", "").strip()}"""')

    ev = state.get("evaluation")
    if ev:
        if ev.get("mate_in") is not None:
            score = f"mat en {abs(ev['mate_in'])} pour les {'Blancs' if ev['mate_in'] > 0 else 'Noirs'}"
        elif ev.get("score_cp") is not None:
            cp = ev["score_cp"]
            camp = "Blancs" if cp > 0 else "Noirs"
            if abs(cp) < 30:
                score = "position équilibrée"
            else:
                score = f"avantage aux {camp} de {abs(cp) / 100:.1f} pion"
        else:
            score = "non disponible"
        lines.append(f"Évaluation Stockfish (profondeur {ev.get('depth')}) : {score}.")
        if ev.get("best_move"):
            # La variante alterne les camps : on les nomme pour ne pas attribuer un coup au mauvais camp.
            camps = ("Noirs", "Blancs") if state.get("trait") == "black" else ("Blancs", "Noirs")
            pv = ", ".join(f"{coup} ({camps[i % 2]})" for i, coup in enumerate(ev.get("pv", [])[:6]))
            lines.append(f"Meilleur coup selon Stockfish : {ev['best_move']} (suite prévue : {pv}).")
        lines.append("Explique simplement qui est mieux et pourquoi le coup proposé est bon.")

    if state.get("erreurs"):
        lines.append("Note : certaines informations n'ont pas pu être obtenues ; dis-le brièvement.")

    return "\n".join(lines)


def fallback_explanation(state: dict[str, Any]) -> str:
    """Texte de secours, sans LLM, pour que l'API réponde toujours quelque chose d'utile."""
    parts = []
    ouverture = state.get("ouverture")
    if ouverture and ouverture.get("name"):
        parts.append(f"Ouverture : {ouverture['name']} ({ouverture.get('eco', '')}).")
    coups = state.get("coups_theoriques") or []
    if coups:
        top = ", ".join(f"{c['san']} ({c['games']} parties)" for c in coups[:3])
        parts.append(f"Coups théoriques les plus joués : {top}.")
    ev = state.get("evaluation")
    if ev and ev.get("best_move"):
        if ev.get("mate_in") is not None:
            parts.append(f"Stockfish annonce un mat en {abs(ev['mate_in'])}.")
        else:
            parts.append(f"Évaluation Stockfish : {ev['score_cp']} centipions.")
        parts.append(f"Meilleur coup : {ev['best_move']}.")
    if state.get("partie_terminee"):
        parts.append("La partie est terminée dans cette position.")
    if not parts:
        parts.append("Aucune information disponible pour cette position.")
    return " ".join(parts)
