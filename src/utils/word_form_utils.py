"""Word forms shared by the picture lookups: a plural is matched by its singular ("olives" finds `olive.png`,
"hazelnuts" a photo titled "Hazelnut ...")."""


def make_singular(word: str) -> str:
    """An English plural's singular, by the common endings; a word that is no plural comes back as it is."""

    if len(word) > 4 and word.endswith("ies"):
        return word[:-3] + "y"
    if len(word) > 4 and word.endswith(("ches", "shes", "sses", "xes")):
        return word[:-2]
    if len(word) > 3 and word.endswith("s") and not word.endswith(("ss", "us", "is")):
        return word[:-1]

    return word
