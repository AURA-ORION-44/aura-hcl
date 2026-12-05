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
import { Line } from 'vue-chartjs'
import {
  Chart as ChartJS, Title, Tooltip, Legend, LineElement, CategoryScale, LinearScale, Filler, PointElement,
  Colors
} from 'chart.js'

ChartJS.register(CategoryScale,
 LinearScale,
 PointElement,
 LineElement,
 Title,
 Tooltip,
 Legend,
 Filler)

const props = defineProps({
  ecgData: Object
})

console.log("ecgdata : ")
console.log(props.ecgData)

const chartData = {
  labels: props.ecgData.date,
  datasets: [{
    data: props.ecgData.data,
    borderColor: '#c4262e'
  }]
}

const chartOptions = {
  responsive: true,
  maintainAspectRatio: false,
  pointRadius: 0,
  plugins: {
    legend: {
      display: false,
    },
    title: {
      text: 'Electrocardiogramme',
    },
  
  }
}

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
