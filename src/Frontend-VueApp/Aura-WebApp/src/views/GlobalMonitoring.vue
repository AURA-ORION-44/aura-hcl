// in the global monitoring only some vital signs are shown :
// ECG (courbe D2)
// SpO2
// pression artérielle (invasive ou non invasive): courbe quand invasive
 // ETCO2 si le patient est intubé
<script setup>
import { ref } from 'vue'

// component logic
// declare some reactive state here.

import ECGChart from '@/components/ECGChart.vue';
import BarChart from '@/components/BarChart.vue';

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

<!--<BarChart/>-->
<p>Diagramme d'ECG:</p>
<ECGChart/>
<p>SPO2 : 90%</p>


</template>

<style scoped>

</style>
