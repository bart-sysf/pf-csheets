<#-- Shows <b> and <i> that the player typed as formatting, only as complete pairs on one line. All other text stays as PCGen gives it. -->
<#function formattedText value>
  <#local result = value />
  <#list 1..2 as pass>
    <#local result = result?replace(r"&lt;([bi])&gt;((?:[^<&\r\n]|&(?!lt;/?[bi]&gt;)|</?[bi]>|<BR/>)*+)&lt;/\1&gt;", "<$1>$2</$1>", "r") />
  </#list>
  <#return result />
</#function>
