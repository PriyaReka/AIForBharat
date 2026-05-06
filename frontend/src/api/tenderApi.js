import axios from 'axios';

const API_BASE_URL = 'http://localhost:8000/api/v1/tender';

export const uploadAndExtractTender = async (file) => {
  const formData = new FormData();
  formData.append("file", file);
  const response = await axios.post(`${API_BASE_URL}/upload-and-extract`, formData);
  return response.data;
};

export const uploadSubmission = async (bidderName, currentRules, files) => {
  const formData = new FormData();
  formData.append("bidder_name", bidderName);
  formData.append("rules_json", JSON.stringify(currentRules));
  Array.from(files).forEach(file => {
    formData.append("files", file);
  });
  const response = await axios.post(`${API_BASE_URL}/upload-submission`, formData);
  return response.data;
};
