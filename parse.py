from langchain_ollama import OllamaLLM
from langchain_core.prompts import ChatPromptTemplate

template = """
Extract the relevant information from the following content.
The content is from the DOM of a webpage.
Extract the info from the following content: {dom_content}
Follow this description to extract the info: {parse_description}
Extracted info:
"""

def parse_with_llama(dom_chunks, parse_description):
    model = OllamaLLM(model="llama3")
    prompt = ChatPromptTemplate.from_template(template)
    chain = prompt | model
    
    parsed_results = []
    
    for i, chunk in enumerate(dom_chunks, start=1):
        response = chain.invoke(
            {"dom_content": chunk, "parse_description": parse_description}
        )
        print(f"Parsed batch: {i} of {len(dom_chunks)}")
        parsed_results.append(str(response))
    
    return "\n\n".join(parsed_results)