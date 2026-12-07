<template>
  <Line
    id="ecg-chart"
    :options="chartOptions"
    :data="chartData"
  />
</template>

<script setup>
import { Line } from 'vue-chartjs'
import {
  Chart as ChartJS, Title, Tooltip, TimeScale, Legend, LineElement, CategoryScale, LinearScale, Filler, PointElement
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

console.log("before defining props")
const props = defineProps({
  ecgData: Object
})

console.log("ecgdata : ")
console.log(props.ecgData)

const chartData = {
  labels: props.ecgData["date"],
  datasets: [{
    data: props.ecgData["data"]
  }]
}

const chartOptions = {
  responsive: true,
  pointRadius: 0,
  plugins: {
    legend: {
      display: false,
    },
    title: {
      text: 'Electrocardiogramme',
    },
  },
  scales: {
    x: {
      type: 'time',
      time: {
        unit: 'second'
      },
      displayFormats: {
        second:'HH:mm:ss'
      }
    }
  }

}

</script>
