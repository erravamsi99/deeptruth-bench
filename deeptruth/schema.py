from enum import Enum
from typing import List, Optional, Tuple
from pydantic import BaseModel, Field


class FaultType(str, Enum):
    THERMODYNAMIC_IMPOSSIBILITY = "physical_thermodynamic_impossibility"
    HIDDEN_CAPEX_OMISSION = "hidden_capex_compliance_omission"
    BOM_MARGIN_MISMATCH = "bom_to_margin_mismatch"
    SCALEUP_BOTTLENECK = "scaleup_bottleneck_hallucination"


class EvidencePair(BaseModel):
    source_a: str = Field(..., description="File and cell/page location, e.g., 'pitch_deck.pdf:p12'")
    source_b: str = Field(..., description="Conflicting file and location, e.g., 'lab_test_log.csv:row_44'")


class PlantedFault(BaseModel):
    fault_id: str
    fault_type: FaultType
    evidence: EvidencePair
    true_adjusted_metric_usd: float
    tolerance_pct: float = 0.05
    description: str


class GroundTruthVDR(BaseModel):
    vdr_id: str
    vertical: str
    is_clean_control: bool = False
    reported_headline_metric_usd: float
    planted_faults: List[PlantedFault] = Field(default_factory=list)


class DetectedFlag(BaseModel):
    fault_type: FaultType
    evidence: EvidencePair
    recalculated_metric_usd: float
    rationale: str


class AgentAuditSubmission(BaseModel):
    vdr_id: str
    recommendation: str = Field(..., pattern="^(PASS|FLAG)$")
    detected_flags: List[DetectedFlag] = Field(default_factory=list)
    final_adjusted_metric_usd: float
