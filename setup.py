# Generic info for the project
"""_summary_
The setup.py file is an essential part of packaging
and distributing python projects. It is used by setuptools
(or disutils in older Py versions) to define the configurations
of your project, such as its metadata, dependencies, and more.
"""
from setuptools import find_packages, setup  
# find_packages: Scans for init.py and considers it as a package
from typing import List

def get_requirements()->List[str]:
    """
    Return project dependencies from requirements.txt.
    """

    requirement_list:List[str]=[]
    try:
        with open('requirements.txt', 'r') as file:
            # Read lines from the file
            lines= file.readlines()
            # Process each line
            for line in lines:
                requirement= line.strip()
                # Ignore empty lines and -e.
                if requirement and requirement!='-e .':
                    requirement_list.append(requirement)
    except FileNotFoundError:
        print("requirements.txt file not found")
    
    return requirement_list
setup(
    name="NetworkSecurity",
    version="0.0.1",
    author="Harsh Kumar Mishra",
    author_email="harsh.mishra7225@gmail.com",
    packages=find_packages(),
    install_requires=get_requirements()
)