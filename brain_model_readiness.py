"""Pure readiness assessment; does not probe or download a model."""
from dataclasses import dataclass
@dataclass(frozen=True)
class Readiness:
 ready:bool
 blockers:tuple[str,...]
 warnings:tuple[str,...]
def assess(*,provider:str,model:str,runtime_reachable:bool,model_installed:bool,auth_required:bool=False,auth_configured:bool=False)->Readiness:
 blockers=[]; warnings=[]
 if provider!="local": blockers.append("provider_not_local")
 if not model.strip(): blockers.append("model_not_configured")
 if not runtime_reachable: blockers.append("runtime_unreachable")
 if runtime_reachable and model.strip() and not model_installed: blockers.append("model_not_installed")
 if auth_required and not auth_configured: blockers.append("authentication_not_configured")
 if provider=="local" and runtime_reachable and model_installed: warnings.append("local_model_quality_not_yet_evaluated")
 return Readiness(not blockers,tuple(blockers),tuple(warnings))
