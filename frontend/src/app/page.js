import { Container, Box, Typography } from "@mui/material";
import Chatbot from "@/components/Chatbot";

export default function Home() {
  return (
    <Box
      sx={{
        minHeight: "100vh",
        bgcolor: "background.default",
        py: 8,
      }}
    >
      <Container maxWidth="md">
        <Typography variant="h5" component="h1" fontWeight={600} gutterBottom>
          Dalhousie University
        </Typography>
        <Typography variant="body1" color="text.secondary">
          Use the chat button in the bottom right to ask questions.
        </Typography>
      </Container>

      <Chatbot popupWidth={520} popupHeight={560} title="Dalhousie Chat" />
    </Box>
  );
}
