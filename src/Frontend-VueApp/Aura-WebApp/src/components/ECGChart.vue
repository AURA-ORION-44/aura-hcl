<template>
  <div class="chart-container">
    <Line
      id="ecg-chart"
      :options="chartOptions"
      :data="chartData"
    />
  </div>
</template>

<script setup>
import { computed } from 'vue'
import { Line } from 'vue-chartjs'
import {
  Chart as ChartJS, Title, TimeScale, Tooltip, Legend, LineElement, CategoryScale, LinearScale, Filler, PointElement,
  Colors
} from 'chart.js'
import 'chartjs-adapter-moment'

ChartJS.register(CategoryScale,
 LinearScale,
 PointElement,
 LineElement,
 Title,
 TimeScale,
 Tooltip,
 Legend,
 Filler)

// default : empty sets (for exaplie when we dont need pa)
const props = defineProps({
  ecgData: {
    type: Object,
    default: () => ({ date: [], data: [], isUnique:true})
  },
  paData: {
    type: Object,
    default: () => ({ date: [], data: [], isUnique:true })
  }
})
console.log("paData : ", props.paData)
// x labels come from the ecg dates, or from the pa dates when there is no ecg data
const chartData = computed(() => ({
  labels: (props.ecgData.date ?? []).length > 0 ? props.ecgData.date : props.paData.date,
  datasets: [
    {
      label: 'ECG',
      data: props.ecgData.data,
      borderColor: '#c4262e',
    },
    {
      label: 'PA',
      data: props.paData.data,
      borderColor: '#8e44ad',
      yAxisID: 'y1'
    }
  ]
}))

// each y axis is only displayed when its dataset has values
const chartOptions = computed(() => ({
  responsive: true,
  maintainAspectRatio: false,
  pointRadius: 0,
  scales: {
    x: {
      type: 'time',
      time: {
        unit: 'second'
      },
      displayFormats: {
        second:'HH:mm:ss'
      }
    },
    y: {
      type: 'linear',
      position: 'left',
      display: (props.ecgData.data ?? []).length > 0,
      ticks: { color: '#c4262e' }
    },
    y1: {
      type: 'linear',
      position: 'left',
      display: (props.paData.data ?? []).length > 0,
      grid: { drawOnChartArea: false }, // keep only the first axis gridlines
      ticks: { color: '#8e44ad' }
    }
  },
  plugins: {
    legend: {
      display: false,
    },
    title: {
      text: 'Electrocardiogramme',
    },
  }
}))

</script>

<!-- style to let the chart have the right dimensions -->
<style scoped>
.chart-container {
  position: relative;
  width: 100%;
  height: 100%;
  min-height: 150px;
}

#ecg-chart {
  display: block;
  width: 100%;
}
</style>
