from pydantic import BaseModel


class Feature(BaseModel):
    # Matches Home.jsx features[] exactly
    icon: str    # icon name string (frontend maps to lucide icon)
    title: str
    desc: str
    color: str
