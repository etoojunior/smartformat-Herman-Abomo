from enum import Enum

class DocumentType(str, Enum):
    memoire        = "memoire"
    rapport_stage  = "rapport_stage"
    rapport_projet = "rapport_projet"
    expose         = "expose"
    demande        = "demande"