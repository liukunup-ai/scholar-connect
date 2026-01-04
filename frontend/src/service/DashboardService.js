import axios from 'axios';
import { OpenAPI } from '@/client';

export const DashboardService = {
    async getStats() {
        const token = localStorage.getItem('accessToken');
        const response = await axios.get(`${OpenAPI.BASE}/api/v1/dashboard/stats`, {
            headers: {
                Authorization: `Bearer ${token}`
            }
        });
        return response.data;
    },

    async getCategoryDistribution() {
        const token = localStorage.getItem('accessToken');
        const response = await axios.get(`${OpenAPI.BASE}/api/v1/dashboard/category-distribution`, {
            headers: {
                Authorization: `Bearer ${token}`
            }
        });
        return response.data;
    },

    async getPaperGrowth() {
        const token = localStorage.getItem('accessToken');
        const response = await axios.get(`${OpenAPI.BASE}/api/v1/dashboard/paper-growth`, {
            headers: {
                Authorization: `Bearer ${token}`
            }
        });
        return response.data;
    }
};


