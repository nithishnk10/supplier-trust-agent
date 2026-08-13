from langchain_core.prompts import PromptTemplate
from langchain_core.output_parsers import PydanticOutputParser
from models.supplier_profile import SupplierProfile
from prompts.verification_prompt import VERIFICATION_TEMPLATE
from services.llm_service import LLMService


class VerificationChain:

    def __init__(self):

        self.parser = PydanticOutputParser(
            pydantic_object=SupplierProfile
        )

        self.prompt = PromptTemplate(
            template=VERIFICATION_TEMPLATE,
            input_variables=[
                "evidence"
            ],
            partial_variables={
                "format_instructions":
                    self.parser.get_format_instructions()
            },
        )

        self.llm = LLMService.get_llm()

        self.chain = self.prompt | self.llm | self.parser

    def invoke(self, evidence: str):

      return self.chain.invoke(
          {
              "evidence": evidence
          }
      )
