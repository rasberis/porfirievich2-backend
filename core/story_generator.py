from langchain_google_genai import ChatGoogleGenerativeAI
# what is this?
from langchain_core.output_parsers import PydanticOutputParser
from langchain_core.prompts import ChatPromptTemplate
from core.models import StoryLLMResponse, StoryNodeLLM
from core.prompts import STORY_PROMPT

from core.config import settings

from sqlalchemy.orm import Session
from models.story import Story, StoryNode

import logging 


logger = logging.getLogger()





class StoryGenerator:

    # why do we have to write class method and not static method?
    @classmethod
    def _get_llm(cls):
        return ChatGoogleGenerativeAI(
            model="gemini-3.1-flash-lite-preview", 
            google_api_key=settings.GEMINI_API_KEY
        )
    
    @classmethod
    def generate_story(cls, db: Session, session_id: str, theme: str = "fantasy") -> Story:
        llm = cls._get_llm()  # i don't have to pass cls
        story_parser = PydanticOutputParser(pydantic_object=StoryLLMResponse)
        prompt = ChatPromptTemplate.from_messages([
            (
                "system",  # role
                STORY_PROMPT  # message
            ),
            (
                "human",
                f"Create the story with this theme: {theme}"
            )
        ]).partial(format_instructions=story_parser.get_format_instructions())
        # so partial is basically like .format() for a string?
        # get_format_instructions() is basically to get a json struction to paste into a prompt template?

        # and if invoke has to get a dict (why should I pass a dict, why is there not default value)
        # then why should I pass the format_instructions in the .partial() and not here?
        raw_response = llm.invoke(prompt.invoke({}))

        logger.debug(str(raw_response))

        # Gemini 3.x returns AIMessage.content as a list of content blocks
        # ([{'type': 'text', 'text': ...}, ...]), not a plain string.
        content = raw_response.content
        if isinstance(content, str):
            response_text = content
        elif isinstance(content, list):
            response_text = "".join(
                block["text"]
                for block in content
                if isinstance(block, dict) and block.get("type") == "text"
            )
        else:
            response_text = str(content)

        # what if response of an ai is just invalid because ai just failed to give you the right structure?
        story_structure = story_parser.parse(response_text)

        story_db = Story(
            title=story_structure.title,
            session_id=session_id
        )
        db.add(story_db)
        db.flush()  # to update the session with the object. Is it just making commit() and creating a new session

        root_node_data = story_structure.rootNode
        # if isinstance(root_node_data, dict):
        #     root_node_data = StoryNodeLLM.model_validate(root_node_data)
        # todo: process data

        cls._process_story_node(db, story_db.id, root_node_data, is_root=True)

        db.commit()
        return story_db


    @classmethod
    def _process_story_node(cls, db: Session, story_id: int, node_data: StoryNodeLLM, is_root: bool = False) -> StoryNode:
        node = StoryNode(
            story_id=story_id,
            content=node_data.content if hasattr(node_data, "content") else node_data["content"],
            is_root=is_root,
            is_ending=node_data.isEnding if hasattr(node_data, "isEnding") else node_data["isEnding"],
            is_winning_ending=node_data.isWinningEnding if hasattr(node_data, "isWinningEnding") else node_data["isWinningEnding"],
            options=[]
        )
        db.add(node)
        db.flush()

        if not node.is_ending and (hasattr(node_data, "options") and node_data.options):
            options_list = []
            for option_data in node_data.options:
                next_node = option_data.nextNode

                if isinstance(next_node, dict):
                    next_node = StoryNodeLLM.model_validate(next_node)

                child_node = cls._process_story_node(db, story_id, next_node, False)

                options_list.append({
                    "text": option_data.text,
                    "node_id": child_node.id
                })

            node.options = options_list

        db.flush()
        return node
        
        

        

