from fastapi import FastAPI, HTTPException, Path, Query
import json
from pydantic import BaseModel, Field, EmailStr, field_validator, computed_field
from fastapi.middleware.cors import CORSMiddleware   # CORS -> Cross Origin Resource Sharing

app = FastAPI()
app.add_middleware(
    CORSMiddleware,
    allow_origins=['*'],
    allow_credentials=True, #allow cookies
    allow_headers=['*'],   #authorization allow
    allow_methods=['*']  
)

"""
HTTP Methods:
1. GET -> to just show or display any message on the website or the page or on the application
"""

@app.get("/")    # decorator: / means home page 
# Endpoint -> Where on the URL the below message will be displayed
def greet():
    return {"Hello and welcome to FastAPI!"}

@app.get("/hello")
def hello():
    return {"This is Hello Page"}

# This function opens the json file, reads the data and stores it and return it to the student function
# Helper Function to load data from JSON file
def load_data():
    with open("student.json", "r") as f:
        return json.load(f)

# Helper function to save data in JSON file
def save_data(data):
    with open("student.json", "w") as f:
        json.dump(data, f, indent=4) # indent=4 keeps the file readable

# This function is an endpoint that will display the data from the student.json file when the /stud URL is accessed
@app.get("/stud")
def  student():
    return load_data()


"""
Path Parameters:
Path parameters are used to capture values from the URL path. They are defined in the URL path using curly braces {}.
For example, in the URL /stud/{student_id}, student_id is a path parameter. When a user accesses the URL /stud/S001, the value S001 will be captured as the student_id parameter.
"""
@app.get("/stud/{student_id}")  #{student_id} is a path parameter when user types in the url -> /stud/S001
def get_id(student_id: str = Path(..., description="The ID of the student", examples = ["S001"])):  #annotation -> str means the student_id is a string
    # Path(...) means that the student_id is a required parameter and cannot be left empty
    data = load_data()
    if student_id not in data:
        raise HTTPException(
            status_code=404,
            detail = f"Student with ID {student_id} not found."
        )
    return data[student_id]  # returns the data of the student with the given student_id



"""
Filtering data using query parameters:
? -> after this our query is present in the URL
course=Python -> this is key-value pair, key is course and value is Python
"""

@app.get("/filter")
def filter_student(course : str = Query(None, description="Filter students by course", examples = ["Python", "Data Science"])):  
    #course is a query parameter, Query(None) means that the course parameter is optional and can be left empty
    data = load_data()
    if course is None:
        return data    
    filtered = {}
    for student_id, info in data.items():
        if info["course"].lower() == course.lower():
            filtered[student_id] = info
    return filtered


"""
Sorting and ordering data using query parameters:
sort_by -> this is a query parameter that will be used to sort the data based on the given key
"""

SORT_FIELDS = ["marks", "age", "name"]
SORT_ORDER = ["asc", "desc"]
@app.get("/sort")
def sort_student(
    sort_by:str=Query(None, description="Sort students by field", examples = ["marks", "age", "name"]),
    order:str=Query("asc", description="Sort order", examples = ["asc", "desc"])  #default value of order is asc if not provided in the query parameter
    ):
    if sort_by not in SORT_FIELDS:
        raise HTTPException(
            status_code=404,
            detail = f"Invalid sort_by '{sort_by}'. Choose from {SORT_FIELDS}."
        )
    if order not in SORT_ORDER:
        raise HTTPException(
            status_code=404,
            detail = f"Invalid order '{order}'. Choose from {SORT_ORDER}."
        )
    data = load_data()

    # step-1: Turn the dictionary into a list and putting the ID inside each student
    student = []
    for student_id, info in data.items():
        info["id"] = student_id
        student.append(info)

    # step-2: Sort the list by the chosen field and order
    reverse = (order == "desc") #order is desc then reverse is True else False
    sorted_students = sorted(student, key=lambda s:s[sort_by], reverse=reverse)

    return sorted_students


"""
Pagination: Showing a limited number of records per page and allowing the user to navigate through pages using query parameters.
?page=1 -> this is a query parameter that will be used to show the records of the given page number
&limit=2 -> this is a query parameter that will be used to show the number of records per page
Formulas:
start = (page-1)*limit
end = start + limit
"""
@app.get("/paginate")
def paginate_student(
    page:int = Query(1, ge=1, description="Page number", examples = [1, 2, 3]), # ge-> greater than or equal to 1, means page number cannot be less than 1
    limit:int = Query(2, ge=1, le=100, description="Number of records per page", examples = [2, 5, 10])  # le-> less than or equal to 100, means limit cannot be more than 100
    ):
    data = load_data()
    # Turn the dictionary into a list and putting the ID inside each student
    student = []
    for student_id, info in data.items():
        info["id"] = student_id
        student.append(info)
    start = (page-1)*limit
    end = start + limit

    page_students = student[start:end]
    total_students = len(student)
    return{
        "page":page,
        "limit":limit,
        "total_students":total_students,
        "students":page_students
    }



"""
REQUEST BODY: Sending data to the server in the body of the request. This is used when we want to create or update a resource on the server.

*******POST -> data comes in the body ( a JSON object sent with the request)********
Adding new data
When a function argument is a pydantic model, FastAPI reads it from the body and validates autpmatically. If the data is invalid, FastAPI returns a 422 Unprocessable Entity error with details about the validation errors.
"""

# To check the inputs given by the user, we can use pydantic models. Pydantic models are classes that inherit from BaseModel and define the fields and their types. FastAPI uses these models to validate the request body and return appropriate errors if the data is invalid.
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

# endpoint for creating a new record
@app.post("/create", status_code=201)  #status_code=201 means that the resource has been created successfully
def create_student(student: Student):  #student is a pydantic model, FastAPI will automatically read the request body and validate it
    data = load_data()
    if student.id in data:
        raise HTTPException(
            status_code=400,
            detail = f"Student with ID {student.id} already exists."
        )
    data[student.id] = student.model_dump()#  #model_dump() method is used to convert the pydantic model into a dictionary, id is excluded because it is already present in the key of the dictionary
    save_data(data)
    return {"message": "Student Created Successfully", "student": student}



"""
****PUT -> Changing the existing data
"""
# Pydantic model that provides different optional fields
class StudentUpdate(BaseModel):
    name    : str | None = Field(None, min_length=2, max_length=50)
    age     : int | None = Field(None, gt=0, lt=100)
    course  : str | None = Field(None, max_length=50)
    marks   : int | None = Field(None, ge=0, le=100)
    email   : EmailStr | None = None
@app.put("/update/{student_id}")
def update_student(
    student_update : StudentUpdate,
    student_id : str = Path(..., description="The ID of the student", examples=["S001"])
):
    data = load_data()
    if student_id not in data:
        raise HTTPException(
            status_code=404,
            detail = f"Dtudent with ID {student_id} not found!"
        )
    # Step 1: The student as it is right now.
    existing = data[student_id]

    # Step 2: only the fields the client actually sent
    update = student_update.model_dump(exclude_unset=True) #converting the user input object into dictionary, exclude_unset=True means change only those fiels for which the user changes the value, keep the remaining same as they were(remove them from editable field).

    # Step 3: Copy the new value on the top of old value
    for key, value in update.items(): #key=age, value=new_value
        existing[key] = value

    # Step 4: Check the final student again
    student = Student(id=student_id, **existing)
    data[student_id] = student.model_dump()
    save_data(data)
    return {"Message": "Student Updated Successfully", "Student" : student}



"""
****DELETE
"""
@app.delete("/delete/{student_id}")
def delete_student(
    student_id : str = Path(..., description="The ID of the student", examples=["S001"])
):
    data = load_data()
    if student_id not in data:
        raise HTTPException(
            status_code = 404,
            detail = f"Student with ID {student_id} not found!"
        )
    del data[student_id]
    save_data(data)
    return {"Message": f"Student with ID {student_id} deleted successfully!!"}



