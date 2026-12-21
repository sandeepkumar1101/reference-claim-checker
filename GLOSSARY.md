# Reference Claim Checking

Assessing factual statements in an answer against a supplied reference. The reference is the only source of evidence.

## Language

**Reference**:
The supplied document against which an **Answer** is assessed; it is not assumed to describe every fact.
_Avoid_: Ground truth, external knowledge

**Answer**:
The text whose factual **Claims** are assessed against the **Reference**.

**Claim**:
A factual assertion in an **Answer**, including the qualifiers that determine its meaning. Multiple claims can originate in one sentence.
_Avoid_: Sentence (as a synonym for claim)

**Evidence**:
Passages from the **Reference** used to assess a **Claim**, retaining their original wording and location.
_Avoid_: Similarity (as proof)

**Verdict**:
The assessment of a **Claim** as **SUPPORTED**, **CONTRADICTED**, or **NOT_MENTIONED** relative to the **Reference**.

**SUPPORTED**:
The **Reference** establishes the **Claim** with all material qualifiers accounted for.
_Avoid_: Universally true

**CONTRADICTED**:
The **Reference** establishes an incompatible fact about the same subject, relationship, and context as the **Claim**.
_Avoid_: Missing, unsupported (as synonyms for contradicted)

**NOT_MENTIONED**:
The available **Evidence** does not justify a decisive support or contradiction verdict. This includes missing evidence, unresolved ambiguity, and conflicting passages, distinguished by a **Reason code**.
_Avoid_: False

**Reason code**:
A named category explaining why a **Verdict** was assigned.

**Review required**:
An indication that unresolved ambiguity or conflicting **Evidence** needs human assessment.

**Source span**:
The exact location and wording of an original passage in the **Answer** or **Reference**, distinct from a reconstructed **Claim**.
