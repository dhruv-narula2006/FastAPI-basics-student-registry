from pydantic import BaseModel, Field, EmailStr, field_validator, computed_field

"""
PYDANTIC FUNDAMENTALS
mac: pip3 install pydantic
windows: pip install pydantic
"""

"""
STEP-1: The problem
A normal dictionary accepts any type of data and nobody checks the data.
"""
bad_student = {
    "name":"",
    "age": "Twenty",
    "marks":150,
    "email":"not-an-email"
}
# print(bad_student)

"""
STEP 2: BASEMODEL + TYPE HINTS
We describe a student once. Python checks every student against it.
"""
class SimpleStudent(BaseModel):
    name : str
    age : int
    marks : int

s = SimpleStudent(name="Arav Sharma", age="21", marks=90)
# print(s)

"""
STEP 3: Field() RULES
gt -> greater than
ge -> greater than or equal to
lt -> less than
le -> less than or equal to
"""
class RuleStudent(BaseModel):
    name : str = Field(..., min_length=1, max_length=50) # ... means required field
    age : int = Field(...,gt=0,lt=100)
    marks : int = Field(...,ge=0,le=100)
    course : str = "Python" # default value is Python
    phone : str | None = None # optional field
s = RuleStudent(name="Rohan", age=21, marks=77)
# print(s)

"""
STEP 4: EmailStr
Checks the text really looks like an email address
"""
class EmailStudent(BaseModel):
    name : str
    email : EmailStr
s = EmailStudent(name="Kabir", email="kabir@gmail.com")
# print(s)



"""
STEP 5: Final student model
1. field_validator: our own custom rules
2. computed_field: a value that pydantic calculates for us
"""
class Student(BaseModel):
    id      : str = Field(..., examples = ["S001"])
    name    : str = Field(..., min_length=2, max_length=50)
    age     : int = Field(..., gt=0, le=100)
    course  : str = Field(..., max_length=50)
    marks   : int = Field(..., ge=0, le=100)
    email   : EmailStr

    # Custom Rule: name must contain only letters and spaces
    @field_validator("name")
    @classmethod
    def check_name(cls, value):
        if not value.replace(" ", "").isalpha():
            raise ValueError("Name must contain only letters and spaces")
        
        return value.title() # Capitalize the name

    # creating a method to automatically calculate the grade based on marks using computed_field
    @computed_field
    @property
    def grade(self) -> str :
        if self.marks >= 90:
            return "A+"
        elif self.marks >= 80:
            return "A"
        elif self.marks >= 70:
            return "B"
        elif self.marks >= 60:
            return "C"
        else:
            return "F"

s = Student(id="S001", name="arav sharma", age=21, course="Python", marks=99, email="arav@gmail.com")
# print(s.id)
# print(s.name)
# print(s.age)
# print(s.course)
# print(s.marks)
# print(s.email)
# print(s.grade) # computed field




"""
STEP 6: model_dump()
Turn a model back into a python dictionary (so that we can save it later).
"""
data = s.model_dump()
# print(data)
# print(type(data)) # <class 'dict'>



"""
STEP 7: Check our real data (student.json)
Every student in our file will go through the Student model and be checked for errors.
"""
import json
with open("student.json", "r") as f:
    raw = json.load(f)

for student_id, info in raw.items():
    s = Student(id=student_id, **info) # **info means unpack the dictionary into keyword arguments
    print(s.id, s.name, s.age, s.course, s.marks, s.email, s.grade)