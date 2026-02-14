import logging
from dataclasses import dataclass, field
from typing import AsyncGenerator

from app.llm.client import LLMClient
from app.parts_db.db import PartsDB
from app.pipeline.interpreter import Interpreter
from app.pipeline.parts_selector import PartsSelector
from app.pipeline.validator import Validator
from app.pipeline.cad_generator import CADGenerator
from app.pipeline.wiring_generator import WiringGenerator
from app.pipeline.firmware_generator import FirmwareGenerator
from app.pipeline.assembly_generator import AssemblyGenerator

logger = logging.getLogger(__name__)


@dataclass
class PipelineEvent:
    stage: str
    status: str  # "started", "completed", "error"
    data: dict | None = None
    error: str | None = None


class Orchestrator:
    """Run all 7 pipeline stages sequentially, yielding SSE-friendly events."""

    def __init__(self, llm_client: LLMClient, parts_db: PartsDB):
        self.llm = llm_client
        self.parts_db = parts_db

    async def run(self, prompt: str, project_id: str) -> AsyncGenerator[PipelineEvent, None]:
        """Run all 7 pipeline stages, yielding events for each."""

        # Stage 1: Interpreter
        yield PipelineEvent(stage="interpreter", status="started")
        try:
            interpreter = Interpreter(self.llm)
            spec = await interpreter.run(prompt)
            yield PipelineEvent(stage="interpreter", status="completed", data=spec.model_dump())
        except Exception as e:
            logger.exception("Interpreter failed")
            yield PipelineEvent(stage="interpreter", status="error", error=str(e))
            return

        # Stage 2: Parts Selector
        yield PipelineEvent(stage="parts_selector", status="started")
        try:
            selector = PartsSelector(self.llm, self.parts_db)
            bom = await selector.run(spec)
            yield PipelineEvent(stage="parts_selector", status="completed", data=bom.model_dump())
        except Exception as e:
            logger.exception("Parts selector failed")
            yield PipelineEvent(stage="parts_selector", status="error", error=str(e))
            return

        # Stage 3: Validator
        yield PipelineEvent(stage="validator", status="started")
        try:
            validator = Validator(parts_db=self.parts_db)
            validation = await validator.run(bom, spec)
            yield PipelineEvent(stage="validator", status="completed", data=validation.model_dump())
        except Exception as e:
            logger.exception("Validator failed")
            yield PipelineEvent(stage="validator", status="error", error=str(e))
            return

        # Stage 4: CAD Generator
        yield PipelineEvent(stage="cad_generator", status="started")
        try:
            cad = CADGenerator()
            enclosure = await cad.run(bom, spec)
            # Exclude binary stl_data from the SSE event data
            enclosure_data = enclosure.model_dump()
            enclosure_data.pop("stl_data", None)
            yield PipelineEvent(stage="cad_generator", status="completed", data=enclosure_data)
        except Exception as e:
            logger.exception("CAD generator failed")
            yield PipelineEvent(stage="cad_generator", status="error", error=str(e))
            return

        # Stage 5: Wiring Generator
        yield PipelineEvent(stage="wiring_generator", status="started")
        try:
            wiring_gen = WiringGenerator(self.llm)
            wiring = await wiring_gen.run(bom)
            yield PipelineEvent(stage="wiring_generator", status="completed", data=wiring.model_dump())
        except Exception as e:
            logger.exception("Wiring generator failed")
            yield PipelineEvent(stage="wiring_generator", status="error", error=str(e))
            return

        # Stage 6: Firmware Generator
        yield PipelineEvent(stage="firmware_generator", status="started")
        try:
            firmware_gen = FirmwareGenerator(self.llm)
            firmware = await firmware_gen.run(bom, wiring, spec)
            yield PipelineEvent(stage="firmware_generator", status="completed", data=firmware.model_dump())
        except Exception as e:
            logger.exception("Firmware generator failed")
            yield PipelineEvent(stage="firmware_generator", status="error", error=str(e))
            return

        # Stage 7: Assembly Generator
        yield PipelineEvent(stage="assembly_generator", status="started")
        try:
            assembly_gen = AssemblyGenerator(self.llm)
            assembly = await assembly_gen.run(bom, spec, wiring, enclosure)
            yield PipelineEvent(stage="assembly_generator", status="completed", data=assembly.model_dump())
        except Exception as e:
            logger.exception("Assembly generator failed")
            yield PipelineEvent(stage="assembly_generator", status="error", error=str(e))
            return

        # Final complete event
        yield PipelineEvent(stage="complete", status="completed", data={"project_id": project_id})

    async def refine(
        self,
        original_prompt: str,
        refinement_prompt: str,
        project_id: str,
    ) -> AsyncGenerator[PipelineEvent, None]:
        """Re-run the pipeline with a refinement instruction.

        Runs the interpreter with the original prompt + refinement, then
        re-runs ALL subsequent stages since any spec change can cascade.
        Yields the same event format as ``run()``.
        """
        combined_prompt = original_prompt + "\n\nRefinement: " + refinement_prompt

        # Stage 1: Interpreter (re-run with combined prompt)
        yield PipelineEvent(stage="interpreter", status="started")
        try:
            interpreter = Interpreter(self.llm)
            spec = await interpreter.run(combined_prompt)
            yield PipelineEvent(stage="interpreter", status="completed", data=spec.model_dump())
        except Exception as e:
            logger.exception("Interpreter failed during refinement")
            yield PipelineEvent(stage="interpreter", status="error", error=str(e))
            return

        # Stage 2: Parts Selector
        yield PipelineEvent(stage="parts_selector", status="started")
        try:
            selector = PartsSelector(self.llm, self.parts_db)
            bom = await selector.run(spec)
            yield PipelineEvent(stage="parts_selector", status="completed", data=bom.model_dump())
        except Exception as e:
            logger.exception("Parts selector failed during refinement")
            yield PipelineEvent(stage="parts_selector", status="error", error=str(e))
            return

        # Stage 3: Validator
        yield PipelineEvent(stage="validator", status="started")
        try:
            validator = Validator(parts_db=self.parts_db)
            validation = await validator.run(bom, spec)
            yield PipelineEvent(stage="validator", status="completed", data=validation.model_dump())
        except Exception as e:
            logger.exception("Validator failed during refinement")
            yield PipelineEvent(stage="validator", status="error", error=str(e))
            return

        # Stage 4: CAD Generator
        yield PipelineEvent(stage="cad_generator", status="started")
        try:
            cad = CADGenerator()
            enclosure = await cad.run(bom, spec)
            enclosure_data = enclosure.model_dump()
            enclosure_data.pop("stl_data", None)
            yield PipelineEvent(stage="cad_generator", status="completed", data=enclosure_data)
        except Exception as e:
            logger.exception("CAD generator failed during refinement")
            yield PipelineEvent(stage="cad_generator", status="error", error=str(e))
            return

        # Stage 5: Wiring Generator
        yield PipelineEvent(stage="wiring_generator", status="started")
        try:
            wiring_gen = WiringGenerator(self.llm)
            wiring = await wiring_gen.run(bom)
            yield PipelineEvent(stage="wiring_generator", status="completed", data=wiring.model_dump())
        except Exception as e:
            logger.exception("Wiring generator failed during refinement")
            yield PipelineEvent(stage="wiring_generator", status="error", error=str(e))
            return

        # Stage 6: Firmware Generator
        yield PipelineEvent(stage="firmware_generator", status="started")
        try:
            firmware_gen = FirmwareGenerator(self.llm)
            firmware = await firmware_gen.run(bom, wiring, spec)
            yield PipelineEvent(stage="firmware_generator", status="completed", data=firmware.model_dump())
        except Exception as e:
            logger.exception("Firmware generator failed during refinement")
            yield PipelineEvent(stage="firmware_generator", status="error", error=str(e))
            return

        # Stage 7: Assembly Generator
        yield PipelineEvent(stage="assembly_generator", status="started")
        try:
            assembly_gen = AssemblyGenerator(self.llm)
            assembly = await assembly_gen.run(bom, spec, wiring, enclosure)
            yield PipelineEvent(stage="assembly_generator", status="completed", data=assembly.model_dump())
        except Exception as e:
            logger.exception("Assembly generator failed during refinement")
            yield PipelineEvent(stage="assembly_generator", status="error", error=str(e))
            return

        # Final complete event
        yield PipelineEvent(stage="complete", status="completed", data={"project_id": project_id})
