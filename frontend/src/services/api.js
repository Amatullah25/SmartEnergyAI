
import axios from "axios";

const api = axios.create({
  baseURL: "https://smartenergyai-lzo9.onrender.com",
  timeout: 120000,
});

export const getOverview = async () =>
  (await api.get("/api/overview")).data;

export const getPortfolioTrend = async () =>
  (await api.get("/api/portfolio/trend")).data;

export const getBuildings = async () =>
  (await api.get("/api/buildings")).data;

export const getAnomalies = async (params = {}) =>
  (await api.get("/api/anomalies", { params })).data;

export const getBuildingHistory = async (buildingId, params = {}) =>
  (
    await api.get(
      `/api/buildings/${encodeURIComponent(buildingId)}/history`,
      { params }
    )
  ).data;

export const getAnomalyDetails = async (eventId) =>
  (await api.get(`/api/anomalies/${encodeURIComponent(eventId)}`)).data;

export const getHealth = async () =>
  (await api.get("/api/health")).data;

export const getWeatherAnalysis = async (buildingId = "") =>
  (
    await api.get("/api/weather/analysis", {
      params: buildingId ? { building_id: buildingId } : {},
    })
  ).data;

export const getWeatherBuildings = async () =>
  (await api.get("/api/weather/buildings")).data;

export default api;
