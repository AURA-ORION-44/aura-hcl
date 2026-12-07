// in the global monitoring only some vital signs are shown :
// ECG (courbe D2)
// SpO2
// pression artérielle (invasive ou non invasive): courbe quand invasive
// ETCO2 si le patient est intubé
<script setup>
import moment from 'moment'
import ECGChart from '@/components/ECGChart.vue'
import { computed, onMounted, ref } from 'vue'
import { getListCurrentMonitoredVitalSigns } from '../api.js'

const monitoring = ref([])
let monitored = ref([])
const loading = ref(true)
const error = ref('')

async function load() {
  loading.value = true
  error.value = ''
  try {
    monitoring.value = await getListCurrentMonitoredVitalSigns()
    console.log("Number of monitored vital signs:", monitoring.value.length)
    if (monitoring.value.length != 0) {
      console.log("using monitoring value")
      // put the buffers in form
      for (let i = 0; i < monitoring.value.length; i++) {
        console.log("mon1 = ", monitoring.value[i])
        let mon = monitoring.value[i]
        let bufs = {
          ecg: {
            date: [],
            data: []
          },
          spo2: {
            date: [],
            data:[]
          }
        }
        console.log("bufs created")
        console.log("d,v=", bufs["ecg"]["date"], bufs["ecg"]["data"])
        console.log("ECG length:", mon.buffers["ecg"].values.length)
        for (let k = 0; k < mon.buffers["ecg"].values.length; k++) {
          let dv = mon.buffers["ecg"].values[k]
          const date = moment(dv[0])
          bufs["ecg"]["date"].push(date)
          bufs["ecg"]["data"].push(dv[1])
        }
        console.log("d,v=", bufs["ecg"]["date"], bufs["ecg"]["data"])

        for (let k = 0; k < mon.buffers["spo2"].values.length; k++) {
          let dv = mon.buffers["spo2"].values[k]
          const date = moment(dv[0])
          bufs["spo2"]["date"].push(date)
          bufs["spo2"]["data"].push(dv[1])
        }
        console.log("d,v=", bufs["spo2"]["date"], bufs["spo2"]["data"])

        monitored.value[i] = bufs
      }
      console.log("mon2 = ", monitored.value)
    }
  }
    catch (e) {
    error.value = e.message
  } finally {
    loading.value = false
  }
}
onMounted(load)

</script>

<template>
  <header class="page-header">
    <div class="heading">
      <h2 class="service-name">Service de réanimation</h2>
    </div>
    <div class="title-row">
      <div>
        <h1 class="page-title">Service de monitoring global</h1>
      </div>
    </div>
  </header>

  <div class="page-content">
    <div v-if="loading">
      <p>diagram is loading</p>
    </div>
    <div v-else-if="!error && monitored.length === 0">
      <p>there are no monitored people</p>
    </div>
    <div v-for="mon in loading ? [] : monitored">
      <p class="vital-sign-label">Diagramme d'ECG:</p>
      <!--<ECGChart class="vital-sign-value" v-for="i in monitored.length" :ecgData="monitored[i]['ecg']"/>-->
      <ECGChart class="vital-sign-value"
        :ecgData="mon['ecg']"/>
      <!--<ECGChart class="vital-sign-value" :ecgData="ecgData"/>-->
    </div>

    <div>
      <p class="vital-sign-label"> SPO2 : </p>
      <p class="vital-sign-value"> 90% </p>
    </div>
  </div>
</template>

<style scoped>
.vital-sign-label {
  height: 36px;
  padding: 0 12px;
  font-weight: 500;
}
.vital-sign-value {
  height: 30px;
  padding: 0 12px;
  font-weight: 500;
}
</style>
