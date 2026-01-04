<script setup>
import { useLayout } from '@/layout/composables/layout';
import { onMounted, ref, watch } from 'vue';
import { DashboardService } from '@/service/DashboardService';

const { getPrimary, getSurface, isDarkTheme } = useLayout();

const chartData = ref(null);
const chartOptions = ref(null);
const rawData = ref({});

function setChartData(data) {
    const documentStyle = getComputedStyle(document.documentElement);
    const backgroundColors = [
        documentStyle.getPropertyValue('--p-cyan-500'),
        documentStyle.getPropertyValue('--p-orange-500'),
        documentStyle.getPropertyValue('--p-gray-500'),
        documentStyle.getPropertyValue('--p-blue-500'),
        documentStyle.getPropertyValue('--p-purple-500'),
        documentStyle.getPropertyValue('--p-teal-500'),
        documentStyle.getPropertyValue('--p-yellow-500'),
        documentStyle.getPropertyValue('--p-green-500'),
        documentStyle.getPropertyValue('--p-indigo-500'),
        documentStyle.getPropertyValue('--p-pink-500'),
    ];
    
    const hoverBackgroundColors = [
        documentStyle.getPropertyValue('--p-cyan-400'),
        documentStyle.getPropertyValue('--p-orange-400'),
        documentStyle.getPropertyValue('--p-gray-400'),
        documentStyle.getPropertyValue('--p-blue-400'),
        documentStyle.getPropertyValue('--p-purple-400'),
        documentStyle.getPropertyValue('--p-teal-400'),
        documentStyle.getPropertyValue('--p-yellow-400'),
        documentStyle.getPropertyValue('--p-green-400'),
        documentStyle.getPropertyValue('--p-indigo-400'),
        documentStyle.getPropertyValue('--p-pink-400'),
    ];

    return {
        labels: Object.keys(data),
        datasets: [
            {
                data: Object.values(data),
                backgroundColor: backgroundColors.slice(0, Object.keys(data).length),
                hoverBackgroundColor: hoverBackgroundColors.slice(0, Object.keys(data).length)
            }
        ]
    };
}

function setChartOptions() {
    const documentStyle = getComputedStyle(document.documentElement);
    const textColor = documentStyle.getPropertyValue('--text-color');

    return {
        plugins: {
            legend: {
                labels: {
                    usePointStyle: true,
                    color: textColor
                }
            }
        }
    };
}

onMounted(async () => {
    try {
        rawData.value = await DashboardService.getCategoryDistribution();
        chartData.value = setChartData(rawData.value);
        chartOptions.value = setChartOptions();
    } catch (error) {
        console.error('Failed to fetch category distribution:', error);
    }
});

watch([getPrimary, getSurface, isDarkTheme], () => {
    if (Object.keys(rawData.value).length > 0) {
        chartData.value = setChartData(rawData.value);
        chartOptions.value = setChartOptions();
    }
});
</script>

<template>
    <div class="card flex flex-col items-center">
        <div class="font-semibold text-xl mb-4">Category Distribution</div>
        <Chart type="doughnut" :data="chartData" :options="chartOptions" class="w-full md:w-[30rem]" />
    </div>
</template>
