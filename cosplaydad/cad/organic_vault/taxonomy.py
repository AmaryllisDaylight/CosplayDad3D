"""
Plain-English <-> Scientific Latin Biology & Anatomy Taxonomy Expander (`taxonomy.py`)
======================================================================================
Museum repositories (especially Smithsonian NMNH 3D CC0) catalog most wildlife,
marine, fossil, and botanical scans under scientific Latin genus/family names
(`Canis`, `Carcharhinus`, `Balaenoptera`, `Acropora`, `Panthera`, `Odocoileus`).

This module expands plain-English user queries like `"whale"`, `"shark"`, `"dog"`,
`"cat"`, `"coral"`, `"fern"`, or `"human face"` into matched token synonym groups
so `cd3d vault search` unlocks the full breadth of all 3,451+ CC0 museum scans.
"""

from __future__ import annotations

import re
from typing import Dict, List, Set, Tuple

# Plain-English keyword -> tuple of scientific Latin & common domain synonyms
TAXONOMY_SYNONYMS: Dict[str, Tuple[str, ...]] = {
    # Canids & Carnivores
    "dog": ("dog", "canis", "canid", "wolf", "lupus", "dirus", "vulpes", "fox", "coyote"),
    "wolf": ("wolf", "canis", "lupus", "dirus", "canid"),
    "fox": ("fox", "vulpes", "urocyon"),
    "cat": ("cat", "felis", "felid", "panthera", "lynx", "puma", "smilodon", "lion", "tiger", "leopard", "jaguar"),
    "lion": ("lion", "panthera", "leo", "smilodon"),
    "tiger": ("tiger", "panthera", "tigris", "smilodon"),
    "bear": ("bear", "ursus", "ursid", "arctodus"),
    # Hoofed / Horned / Megafauna
    "deer": ("deer", "odocoileus", "cervus", "cervid", "dicrocerus", "antler", "stag", "elk", "moose"),
    "stag": ("stag", "deer", "cervus", "odocoileus", "antler"),
    "elk": ("elk", "cervus", "alces", "antler"),
    "bull": ("bull", "bos", "bison", "taurus", "bovid", "ox", "buffalo"),
    "horse": ("horse", "equus", "equid", "hipparion", "mesohippus"),
    "elephant": ("elephant", "elephas", "loxodonta", "mammuthus", "mammoth", "mastodon", "proboscid"),
    "mammoth": ("mammoth", "mammuthus", "mastodon", "elephas"),
    "boar": ("boar", "sus", "suid", "archaeotherium", "entelodont", "peccary"),
    "pig": ("pig", "sus", "archaeotherium", "peccary", "boar"),
    "ram": ("ram", "ovis", "capra", "sheep", "goat", "bighorn"),
    # Marine: Whales, Dolphins, Sharks, Fish, Crustaceans, Corals, Shells
    "whale": ("whale", "cetacea", "balaenoptera", "megaptera", "physeter", "mysticeti", "odontoceti", "chonecetus", "basilosaurus", "dolphin", "isthminia", "kekenodon", "herpetocetus"),
    "dolphin": ("dolphin", "delphinus", "tursiops", "isthminia", "odontoceti", "porpoise", "cetacea"),
    "shark": ("shark", "carcharhinus", "carcharodon", "otodus", "megalodon", "sphyrna", "galeocerdo", "lamna", "selachimorpha", "elasmobranch"),
    "fish": ("fish", "teleost", "osteichthyes", "coelacanth", "gar", "lepisosteus", "perca", "salmon", "trout", "tuna", "xiphias", "marlin", "shark", "ray", "ichthy"),
    "ray": ("ray", "manta", "raja", "dasyatis", "stingray", "batoidea"),
    "crab": ("crab", "callinectes", "brachyura", "cancer", "decapod", "lobster", "crustacea"),
    "octopus": ("octopus", "cephalopod", "nautilus", "ammonit", "squid", "cuttlefish"),
    "coral": ("coral", "acropora", "madracis", "porites", "montastraea", "favia", "pocillopora", "scleractinia", "gorgonia", "anthozoa", "reef"),
    "shell": ("shell", "gastropod", "bivalv", "mollusk", "conch", "strombus", "lambis", "cowrie", "nautilus", "ammonit", "trilobite", "alasmidonta", "anodonta"),
    "turtle": ("turtle", "chelonia", "testud", "trachemys", "caretta", "dermochelys", "tortoise"),
    "seal": ("seal", "phoca", "leptophoca", "pinniped", "walrus", "odobenus", "otaria"),
    # Reptiles, Dinosaurs, Birds, Insects
    "dragon": ("dragon", "crocodylus", "tomistoma", "alligator", "allosaurus", "tyrannosaurus", "varanus", "draco", "pterosaur", "theropod"),
    "croc": ("croc", "crocodylus", "tomistoma", "gavialis", "alligator", "caiman", "crocodil"),
    "crocodile": ("crocodile", "crocodylus", "tomistoma", "gavialis", "alligator", "crocodil"),
    "alligator": ("alligator", "crocodylus", "tomistoma", "caiman"),
    "snake": ("snake", "serpentes", "python", "boa", "crotalus", "viper", "cobra", "elapid"),
    "lizard": ("lizard", "varanus", "iguana", "lacerta", "gecko", "chameleon", "skink", "sauria"),
    "dinosaur": ("dinosaur", "allosaurus", "tyrannosaurus", "triceratops", "stegosaurus", "camarasaurus", "diplodocus", "edmontosaurus", "ceratops", "theropod", "diplocaulus"),
    "bird": ("bird", "aves", "corvus", "raven", "eagle", "aquila", "haliaeetus", "owl", "bubo", "hawk", "falco", "penguin", "pelican", "skull"),
    "eagle": ("eagle", "aquila", "haliaeetus", "raptor", "hawk", "falco"),
    "owl": ("owl", "bubo", "strix", "tyto", "strigiformes"),
    "raven": ("raven", "corvus", "crow"),
    "bat": ("bat", "chiroptera", "myotis", "pteropus", "desmodus"),
    "insect": ("insect", "beetle", "coleoptera", "scarab", "butterfly", "lepidoptera", "mantis", "dragonfly", "bee", "wasp", "ant", "arthropod"),
    "beetle": ("beetle", "coleoptera", "scarab", "dynastes", "lucanus"),
    # Plants, Trees, Leaves, Flowers, Fungi
    "plant": ("plant", "botany", "botanical", "fern", "palm", "anthurium", "calathea", "celandine", "succulent", "monstera", "shrub", "bush", "leaf", "leaves", "flower", "flora", "foliage", "ivy", "vine", "moss"),
    "flower": ("flower", "blossom", "petal", "anthurium", "celandine", "rose", "lotus", "orchid", "lily", "flora", "botany"),
    "leaf": ("leaf", "leaves", "foliage", "fern", "palm", "monstera", "calathea", "anthurium", "ivy", "frond"),
    "fern": ("fern", "pterid", "polypod", "frond", "foliage", "botany"),
    "tree": ("tree", "trunk", "stump", "bark", "root", "branch", "log", "wood", "quiver", "oak", "pine", "driftwood"),
    "wood": ("wood", "trunk", "stump", "bark", "root", "branch", "log", "driftwood", "tree", "timber", "carved"),
    "root": ("root", "stump", "trunk", "bark", "branch", "driftwood", "gnarled"),
    "mushroom": ("mushroom", "fungi", "fungus", "toadstool", "agaric", "bolete", "polypore"),
    # Human, Medical, Anatomy, Statues
    "human": ("human", "homo", "sapiens", "bust", "portrait", "figure", "statue", "mask", "hand", "torso", "face", "anatom", "skeleton", "skull"),
    "face": ("face", "mask", "bust", "portrait", "head", "life mask", "sculpture", "statue", "lincoln", "jackson"),
    "bust": ("bust", "portrait", "head", "statue", "sculpture", "mask"),
    "hand": ("hand", "palm", "finger", "manus", "gauntlet", "phalang", "carpal"),
    "medical": ("medical", "anatom", "skull", "cranium", "skeleton", "spine", "vertebra", "heart", "brain", "rib", "pelvis", "femur", "hand", "organ", "bone"),
    "skull": ("skull", "cranium", "crania", "mandible", "calvaria", "osteo"),
    "bone": ("bone", "osteo", "skeleton", "vertebra", "femur", "humerus", "rib", "jaw", "mandible", "claw", "talon", "horn", "antler"),
    "claw": ("claw", "talon", "ungual", "allosaurus", "raptor", "phalanx"),
    "statue": ("statue", "sculpture", "bust", "figure", "buddha", "gargoyle", "relief", "carved", "marble", "bronze"),
    "rock": ("rock", "boulder", "cliff", "stone", "slate", "granite", "basalt", "coastal"),
}


def expand_query_token_groups(query: str) -> List[Set[str]]:
    """
    Split a plain-English query into AND-joined token groups, where each token
    expands to an OR-set of scientific Latin & common synonyms.

    Example: `"whale skull"` -> `[{"whale", "cetacea", "balaenoptera", ...}, {"skull", "cranium", ...}]`
    """
    raw_tokens = [t.lower() for t in re.split(r"[\s,;/]+", query.strip()) if t]
    groups: List[Set[str]] = []
    for tok in raw_tokens:
        # Handle simple English plurals (`whales` -> `whale`, `dogs` -> `dog`, `wolves` -> `wolf`)
        base = tok
        if base == "wolves":
            base = "wolf"
        elif base == "leaves":
            base = "leaf"
        elif base.endswith("ies") and len(base) > 4:
            base = base[:-3] + "y"
        elif base.endswith("es") and base[:-2] in TAXONOMY_SYNONYMS:
            base = base[:-2]
        elif base.endswith("s") and len(base) > 3 and base[:-1] in TAXONOMY_SYNONYMS:
            base = base[:-1]

        syns = set(TAXONOMY_SYNONYMS.get(base, (tok,)))
        syns.add(tok)
        syns.add(base)
        groups.append(syns)
    return groups


def matches_expanded_query(haystack_lower: str, token_groups: List[Set[str]]) -> Tuple[bool, int]:
    """
    Return `(matched, relevance_score)` against a lowercased metadata haystack.
    Every token group must match at least one synonym; exact original-word matches
    receive a higher score than broad synonym matches.
    """
    if not token_groups:
        return True, 1
    score = 0
    for grp in token_groups:
        hits = [s for s in grp if s in haystack_lower]
        if not hits:
            return False, 0
        # Reward longer/more specific Latin or exact hits
        score += 5 + min(5, max(len(h) for h in hits) // 2)
    return True, score
