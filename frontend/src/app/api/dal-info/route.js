export async function GET() {
  const mockData = {
    lastUpdated: new Date().toISOString(),
    summary: "Latest Dalhousie University website information (mock).",
    links: [
      { label: "Admissions", href: "https://www.dal.ca/admissions" },
      { label: "Academic Calendar", href: "https://www.dal.ca/academics" },
      { label: "Student Services", href: "https://www.dal.ca/campus_life" },
    ],
  };
  return Response.json(mockData);
}
