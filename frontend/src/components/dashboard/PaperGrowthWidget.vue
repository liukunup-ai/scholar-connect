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

    return {
        labels: Object.keys(data),
        datasets: [
            {
                label: 'Published Papers',
                data: Object.values(data),
                fill: false,
                borderColor: documentStyle.getPropertyValue('--p-primary-500'),
                tension: 0.4
            }
        ]
    };
}

function setChartOptions() {
    const documentStyle = getComputedStyle(document.documentElement);
    const textColor = documentStyle.getPropertyValue('--text-color');
    const textColorSecondary = documentStyle.getPropertyValue('--text-color-secondary');
    const surfaceBorder = documentStyle.getPropertyValue('--surface-border');

    return {
        maintainAspectRatio: false,
        aspectRatio: 0.6,
        plugins: {
            legend: {
                labels: {
                    color: textColor
                }
            }
        },
        scales: {
            x: {
                ticks: {
                    color: textColorSecondary
                },
                grid: {
                    color: surfaceBorder
                }
            },
            y: {
                ticks: {
                    color: textColorSecondary
                },
                grid: {
                    color: surfaceBorder
                }
            }
        }
    };
}

onMounted(async () => {
    try {
        rawData.value = await DashboardService.getPaperGrowth();
        chartData.value = setChartData(rawData.value);
        chartOptions.value = setChartOptions();
    } catch (error) {
        console.error('Failed to fetch paper growth:', error);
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
    <div class="card">
        <div class="font-semibold text-xl mb-4">Paper Growth</div>
        <Chart type="line" :data="chartData" :options="chartOptions" class="h-80" />
    </div>
</template>
