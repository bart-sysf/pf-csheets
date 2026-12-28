<#if (pcstring('PORTRAIT') != '')>
<div class="no-break">
<div style="margin:6px 0 2px; text-align:center;">
  <img src="${pcstring('PORTRAIT')?replace("^.*[/\\\\]", "", "rs")?url('UTF-8')}" style="max-height:280px; height:auto; width:auto; max-width:100%; object-fit:contain; border:3px solid var(--c5); box-shadow: 0 2px 8px rgba(0,0,0,0.2);" alt="${pcstring('NAME')}" />
</div>
</div>
</#if>
